import re
from urllib.parse import urlparse
from rest_framework.serializers import ValidationError


def validate_youtube_url(value):
    """Проверяет, что переданная ссылка ведёт исключительно на youtube.com."""
    if not value:
        return
    parsed_url = urlparse(value)
    domain = parsed_url.netloc.lower()
    if domain not in ('youtube.com', 'www.youtube.com'):
        raise ValidationError(
            'Допускаются ссылки только на ресурс youtube.com. Ссылки на сторонние сайты запрещены.'
        )


class NoExternalLinksValidator:
    """Проверяет текстовые поля курса/урока на отсутствие ссылок на сторонние ресурсы, кроме youtube.com."""

    def __init__(self, fields):
        self.fields = fields

    def __call__(self, attrs):
        url_pattern = re.compile(r'https?://[^\s<>"\']+|www\.[^\s<>"\']+')
        for field in self.fields:
            text = attrs.get(field)
            if not text:
                continue
            found_urls = url_pattern.findall(text)
            for url in found_urls:
                full_url = url if url.startswith(('http://', 'https://')) else f'https://{url}'
                domain = urlparse(full_url).netloc.lower()
                if domain not in ('youtube.com', 'www.youtube.com'):
                    raise ValidationError(
                        {field: 'В материалах запрещены ссылки на сторонние ресурсы, кроме youtube.com.'}
                    )
