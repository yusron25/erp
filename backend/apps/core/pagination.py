from rest_framework.pagination import PageNumberPagination


class StandardPagination(PageNumberPagination):
    """Pagination default: 25/halaman, bisa di-override dengan ?page_size= (maks 1000)."""

    page_size = 25
    page_size_query_param = "page_size"
    max_page_size = 1000
