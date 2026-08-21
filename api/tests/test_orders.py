# api/tests/test_orders.py
import pytest
from django.urls import reverse
from rest_framework import status
from api.models import Order, OrderItem


@pytest.mark.django_db
class TestOrdersAPI:

    def test_get_orders_authorized(self, auth_client):
        """Тест получения списка заказов авторизованным пользователем"""
        url = reverse('order-list')
        response = auth_client.get(url)
        assert response.status_code == status.HTTP_200_OK

    def test_create_order(self, auth_client, product):
        """Тест создания заказа"""
        url = reverse('order-list')
        data = {
            'products': [
                {
                    'product': product.id,
                    'quantity': 2
                }
            ]
        }

        response = auth_client.post(url, data, format='json')

        # ===== ОТЛАДКА =====
        print("\n" + "=" * 60)
        print("URL:", url)
        print("Data:", data)
        print("Status:", response.status_code)
        print("Response data:", response.data)
        print("=" * 60 + "\n")
        # ===================

        assert response.status_code == status.HTTP_201_CREATED
        assert Order.objects.count() == 1
        assert OrderItem.objects.count() == 1

        order = Order.objects.first()
        assert order.total_price == product.price * 2

    def test_create_order_with_insufficient_stock(self, auth_client, product):
        """Тест создания заказа при недостатке товара"""
        product.in_stock = 1
        product.save()

        url = reverse('order-list')
        data = {
            'products': [
                {
                    'product': product.id,
                    'quantity': 5
                }
            ]
        }

        response = auth_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert Order.objects.count() == 0