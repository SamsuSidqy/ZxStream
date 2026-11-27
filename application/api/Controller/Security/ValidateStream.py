from django.http import HttpResponse, HttpResponseForbidden
from django.views import View
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from database.models import Streaming, KategoriStreaming
from core.Utils.StreamsUtils.StreamingPluggin import StreamingPluggin
from django.utils import timezone
from datetime import timedelta

from database.models import StreamKey

MAX_DURATION = timedelta(hours=5)

@method_decorator(csrf_exempt, name='dispatch')
class ValidateStreamView(View):
	def post(self, request, *args, **kwargs):
		# 1. Validasi keamanan: Pastikan request hanya berasal dari localhost / internal Docker
		client_ip = request.META.get('REMOTE_ADDR')
		allowed_ips = ['127.0.0.1', '::1', '172.17.0.1']
		if client_ip not in allowed_ips and not client_ip.startswith('172.'):
			print('ditolak')
			return HttpResponseForbidden("Akses ditolak: Bukan dari localhost.")


		streams = Streaming.objects.values_list('keystream__stream', flat=True)
		setinganStream = StreamingPluggin()
		key_stream_online = setinganStream.check_rtmp_stat_multiple(list(streams))


		if len(key_stream_online) >= 10:
			return HttpResponseForbidden("Maximal Yang Bisa Live Streaming (10 Streaming)")

		# 2. Ambil data stream key yang dikirim oleh Nginx-RTMP
		stream_key = request.POST.get('name')
		# 3. Logika validasi stream key (sesuaikan dengan database Anda)
		stream = StreamKey.objects.filter(stream=stream_key).first()
		if stream:
			# Status 200 OK: Nginx mengizinkan streaming dimulai

			if stream.id == 1:
				return HttpResponse("OK", status=200)

			if stream.on_start is None:
				stream.on_start = timezone.now()
				stream.saveSession()
				return HttpResponse("OK", status=200)

			if stream.on_start:
				now = timezone.localtime(timezone.now())
				start_local = timezone.localtime(stream.on_start)

				is_same_day = now.date() == start_local.date()
				is_limit = (now - start_local) >= MAX_DURATION

				if not is_same_day:
					# Hari baru: mulai hitung ulang dari sekarang
					stream.on_start = timezone.now()
					stream.saveSession()
					return HttpResponse("OK", status=200)

				if is_limit:
					return HttpResponseForbidden("Sesi Streaming Sudah Limit")
		else:
			# Status 403 Forbidden: Nginx menolak streaming
			return HttpResponseForbidden("Stream key salah!")

	def get(self, request, *args, **kwargs):
		# Mencegah akses via browser (GET request)
		return HttpResponseForbidden("Metode tidak diizinkan.")


@method_decorator(csrf_exempt, name='dispatch')
class ValidateLimitStreamView(View):
	def post(self, request, *args, **kwargs):
		# 1. Validasi keamanan: Pastikan request hanya berasal dari localhost / internal Docker
		client_ip = request.META.get('REMOTE_ADDR')
		allowed_ips = ['127.0.0.1', '::1', '172.17.0.1']
		if client_ip not in allowed_ips and not client_ip.startswith('172.'):
			print('ditolak')
			return HttpResponseForbidden("Akses ditolak: Bukan dari localhost.")


		streams = Streaming.objects.values_list('keystream__stream', flat=True)

		if request.POST.get("call") != "update_publish":			
			return HttpResponse("OK")

		# 2. Ambil data stream key yang dikirim oleh Nginx-RTMP
		stream_key = request.POST.get('name')
		
		# 3. Logika validasi stream key (sesuaikan dengan database Anda)
		stream = StreamKey.objects.filter(stream=stream_key).first()
		if stream:
			if stream.id == 1:
				return HttpResponse("OK", status=200)
			# Status 200 OK: Nginx mengizinkan streaming dimulai
			if stream.on_start is None:
				stream.on_start = timezone.now()
				stream.saveSession()
				return HttpResponse("OK", status=200)

			if stream.on_start:
				now = timezone.localtime(timezone.now())
				start_local = timezone.localtime(stream.on_start)

				is_same_day = now.date() == start_local.date()
				is_limit = (now - start_local) >= MAX_DURATION

				if not is_same_day:
					# Hari baru: mulai hitung ulang dari sekarang
					stream.on_start = timezone.now()
					stream.saveSession()
					return HttpResponse("OK", status=200)

				if is_limit:
					return HttpResponseForbidden("Sesi Streaming Sudah Limit")

				return HttpResponse("OK", status=200)
		else:
			print("stream_keysalah")
			# Status 403 Forbidden: Nginx menolak streaming
			return HttpResponseForbidden("Stream key salah!")

	def get(self, request, *args, **kwargs):
		# Mencegah akses via browser (GET request)
		return HttpResponseForbidden("Metode tidak diizinkan.")