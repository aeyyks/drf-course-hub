import re
from urllib.parse import urlparse
from rest_framework import serializers


class YouTubeOnlyValidator:
    """Проверяет, что ссылки в поле ведут только на youtube.com (или youtu.be)."""

    def __init__(self, field):
        self.field = field

    def __call__(self, value):
        field_value = dict(value).get(self.field)
        if not field_value:
            return

        # Находим все URL-адреса в переданном значении (подойдет и для URLField, и для TextField)
        urls = re.findall(r'https?://[^\s<>"]+|www\.[^\s<>"]+', str(field_value))

        # Если передана строка без протокола, но это URLField — проверяем саму строку
        if not urls and self.field == 'video_url':
            urls = [str(field_value)]

        allowed_domains = ('youtube.com', 'www.youtube.com', 'https://youtube.com', 'youtu.be')

        for url in urls:
            parsed_url = urlparse(url if url.startswith(('http://', 'https://')) else f'http://{url}')
            domain = parsed_url.netloc.lower()
            if domain not in allowed_domains:
                raise serializers.ValidationError(
                    f'Запрещено использовать ссылки на сторонние ресурсы ({domain}). Разрешен только youtube.com.'
                )
