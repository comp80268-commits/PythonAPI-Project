import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

import pytest
from django.core.management import call_command
from rest_framework.test import APIClient
from django.contrib.auth.models import User
from rest_framework_simplejwt.tokens import AccessToken


@pytest.fixture(scope='session')
def django_db_setup(django_db_blocker):
    """Создание схемы БД для тестов"""
    with django_db_blocker.unblock():
        call_command('migrate', verbosity=0)


@pytest.fixture(autouse=True)
def clear_database(db):
    """Очистка БД перед каждым тестом"""
    from api.models import OrderItem, Order, Product, Category
    OrderItem.objects.all().delete()
    Order.objects.all().delete()
    Product.objects.all().delete()
    Category.objects.all().delete()
    User.objects.exclude(is_superuser=True).delete()


@pytest.fixture
def user(db):
    """Фикстура для создания тестового пользователя"""
    return User.objects.create_user(
        username='testuser',
        password='testpass123',
        email='test@example.com'
    )


@pytest.fixture
def api_client():
    """Базовый API клиент"""
    return APIClient()


@pytest.fixture
def auth_client(api_client, user):
    """API клиент с JWT токеном"""
    token = AccessToken.for_user(user)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
    return api_client


@pytest.fixture
def category(db):
    """Фикстура для создания категории"""
    from api.models import Category
    return Category.objects.create(
        name='Ноутбуки',
        slug='notebooks'
    )


@pytest.fixture
def product(db, category, user):
    """Фикстура для создания товара"""
    from api.models import Product
    return Product.objects.create(
        category=category,
        seller=user,
        name='MacBook Pro',
        price=150000.00,
        description='Отличный ноутбук',
        is_available=True,
        in_stock=10
    )