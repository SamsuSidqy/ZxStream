import xml.etree.ElementTree as ET

from django.views.generic import TemplateView, FormView
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib import messages
from django.shortcuts import redirect
from django.contrib.auth import get_user_model
from django.urls import reverse_lazy

from core.Utils.StreamsUtils.StreamingPluggin import StreamingPluggin
from database.models import Streaming, KategoriStreaming
from stream.utils.RegisterForm import UserRegisterForm

User = get_user_model()
MAX_REGISTERED_USERS = 50

class HomePage(TemplateView):
	template_name = 'stream/apps.html'

	def get_context_data(self, **kwargs):
		# Call the base implementation first to get the existing context
		context = super().get_context_data(**kwargs)
		context['kategori'] = KategoriStreaming.objects.all()

		# Get query parameters from self.request.GET
		kategori = self.request.GET.get('zx_kategori', '')
		
		if kategori:
			streams = Streaming.objects.filter(kategori__slug=kategori).values_list('keystream__stream', flat=True)
		else:
			streams = Streaming.objects.values_list('keystream__stream', flat=True)

		streaming_init = StreamingPluggin()
		key_stream_online = streaming_init.check_rtmp_stat_multiple(list(streams))

		context['streamOnline'] = Streaming.objects.filter(keystream__stream__in=key_stream_online)
		
		return context


class LoginPage(LoginView):
	template_name = 'stream/login.html'
	

	# 2. Mencegah user yang sudah login mengakses halaman login
	def dispatch(self, request, *args, **kwargs):
		if request.user.is_authenticated:
			return redirect('/studio/')
		return super().dispatch(request, *args, **kwargs)

	def get_success_url(self):
		return '/studio/'

class RegisterPage(FormView):
    template_name = "stream/register.html"
    form_class = UserRegisterForm
    success_url = "/auth/login"

    def dispatch(self, request, *args, **kwargs):
        if User.objects.count() >= MAX_REGISTERED_USERS:
            messages.error(
                request,
                "Kuota Uji Coba sudah penuh (maksimal 50 akun). Hub Developer",
            )
            return redirect("/auth/login")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        if User.objects.count() >= MAX_REGISTERED_USERS:
            messages.error(
                self.request,
                "Kuota Uji Coba sudah penuh (maksimal 50 akun). Hub Developer",
            )
            return redirect("/auth/login")

        form.save()
        messages.success(
            self.request,
            "Registrasi berhasil! Silakan login menggunakan akun Anda.",
        )
        return super().form_valid(form)

class LogouPage(LogoutView):

	def get_success_url(self):
		return '/'