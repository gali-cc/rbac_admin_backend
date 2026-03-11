from rest_framework.pagination import PageNumberPagination


class MyListPagination(PageNumberPagination):
    page_query_param = 'pageNumber'
    page_size_query_param = 'pageSize'
    page_size = 10
