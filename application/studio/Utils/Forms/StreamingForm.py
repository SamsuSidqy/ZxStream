import os

from django import forms

from io import BytesIO
from django.conf import settings
from PIL import Image

from database.models import Streaming, StreamKey

ALLOWED_EXTENSIONS = {".webp", ".png", ".jpeg", ".jpg"}
ALLOWED_PIL_FORMATS = {"WEBP", "PNG", "JPEG", "JPG"}

class StreamForm(forms.ModelForm):
	filegambar = forms.ImageField(
		required=False,
		label="Thumbnail",
	)

	class Meta:
		model = Streaming
		fields = [
			"title",
			"deskripsi",
			"keystream",
			"kategori",
			"user",
			"kode",
			"filegambar",
		]
	def __init__(self, *args, request=None, **kwargs):
		super().__init__(*args, **kwargs)
		self.request = request
		self.fields["keystream"].required = False
		self.fields["kode"].required = False


	def validate_image_format(self,uploaded_file):
	    ext = os.path.splitext(uploaded_file.name)[1].lower()
	    if ext not in ALLOWED_EXTENSIONS:
	        raise ValidationError(
	            "Format file tidak didukung. Hanya diperbolehkan: WEBP, PNG, JPEG, atau JPG."
	        )

	    # Cek isi asli file menggunakan Pillow
	    current_pos = uploaded_file.tell() if hasattr(uploaded_file, "tell") else None
	    try:
	        uploaded_file.seek(0)
	        with Image.open(uploaded_file) as img:
	            img.verify()
	            pil_format = (img.format or "").upper()
	            if pil_format not in ALLOWED_PIL_FORMATS:
	                raise ValidationError(
	                    "Isi file bukan gambar WEBP, PNG, JPEG, atau JPG yang valid."
	                )
	    except UnidentifiedImageError:
	        raise ValidationError(
	            "File bukan gambar yang valid atau file rusak."
	        )
	    finally:
	        if current_pos is not None:
	            uploaded_file.seek(current_pos)
	        else:
	            uploaded_file.seek(0)


	def compress_to_webp(self,uploaded_file, max_bytes=100 * 1024):
		"""Mengonversi dan mengompres gambar ke WebP hingga ukurannya di bawah max_bytes."""
		img = Image.open(uploaded_file)

		# Konversi mode agar aman disimpan sebagai WebP (misal RGBA/P -> RGB atau tetap RGBA jika transparansi diperlukan)
		if img.mode in ("P", "LA"):
			img = img.convert("RGBA" if "transparency" in img.info else "RGB")
		elif img.mode == "CMYK":
			img = img.convert("RGB")

		# Opsional: batasi resolusi awal jika gambar terlalu besar agar lebih cepat dikompres
		max_dimension = 1600
		if max(img.size) > max_dimension:
			img.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)

		quality = 85
		min_quality = 20

		while quality >= min_quality:
			buffer = BytesIO()
			img.save(buffer, format="WEBP", quality=quality, method=6)
			if buffer.tell() <= max_bytes:
				return buffer.getvalue()
			quality -= 5

		# Jika di quality 20 masih lebih dari 100 KB, kecilkan dimensi secara bertahap
		while True:
			width, height = img.size
			if width < 200 or height < 200:
				break
			img = img.resize((int(width * 0.85), int(height * 0.85)), Image.Resampling.LANCZOS)
			buffer = BytesIO()
			img.save(buffer, format="WEBP", quality=min_quality, method=6)
			if buffer.tell() <= max_bytes:
				return buffer.getvalue()

		return buffer.getvalue()


	def save(self, commit=True):
		user = self.request.user

		old_instance = Streaming.objects.filter(user=user).first()
		streamkey = StreamKey.objects.filter(user=user).first()

		if old_instance:
			# UPDATE object lama
			instance = old_instance

			instance.title = self.cleaned_data.get("title")
			instance.deskripsi = self.cleaned_data.get("deskripsi")
			instance.kategori = self.cleaned_data.get("kategori")

		else:
			# CREATE object baru
			instance = super().save(commit=False)

			instance.user = user
			instance.keystream = streamkey
			instance.kode = "SALD1293"

		# Pastikan field otomatis/relasi tetap ada
		instance.keystream = streamkey
		instance.kode = "SALD1293"
		instance.user = user

		filegambar = self.cleaned_data.get("filegambar")

		if filegambar:
			self.validate_image_format(filegambar)
			upload_dir = os.path.join(settings.MEDIA_ROOT, "thumbnail")
			os.makedirs(upload_dir, exist_ok=True)

			# Ganti ekstensi file asli menjadi .webp
			base_name, _ = os.path.splitext(filegambar.name)
			filename = f"{base_name}.webp"
			file_path = os.path.join(upload_dir, filename)

			webp_bytes = self.compress_to_webp(filegambar, max_bytes=100 * 1024)

			with open(file_path, "wb+") as destination:
				destination.write(webp_bytes)

			# Sesuaikan dengan field model kamu (misal relative path "thumbnail/nama.webp" atau nama file saja)
			instance.thumbnail = filename

		if commit:
			instance.save()

		return instance


