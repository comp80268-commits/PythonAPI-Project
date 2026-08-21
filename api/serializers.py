from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Category, Product, Order, OrderItem


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'slug']


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email']


# ============================================================
# ProductSerializer
# ============================================================

class ProductSerializer(serializers.ModelSerializer):
    category_detail = CategorySerializer(source='category', read_only=True)
    seller_detail = UserSerializer(source='seller', read_only=True)
    products_count = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            'id', 'name', 'price', 'description',
            'category', 'category_detail',
            'seller', 'seller_detail',
            'is_available', 'in_stock',
            'created_at', 'products_count'
        ]

    def get_products_count(self, obj):
        return obj.category.products.count()


# ============================================================
# OrderItemSerializer (для чтения)
# ============================================================

class OrderItemSerializer(serializers.ModelSerializer):
    product_detail = ProductSerializer(source='product', read_only=True)

    class Meta:
        model = OrderItem
        fields = ['id', 'product', 'product_detail', 'quantity', 'price']


# ============================================================
# OrderItemCreateSerializer (для создания)
# ============================================================

class OrderItemCreateSerializer(serializers.Serializer):
    """Сериализатор для создания элементов заказа"""
    product = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1)
    price = serializers.DecimalField(max_digits=10, decimal_places=2, required=False)

    def validate(self, data):
        product_id = data.get('product')
        quantity = data.get('quantity', 0)

        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            raise serializers.ValidationError({"product": "Товар не найден"})

        if not product.is_available:
            raise serializers.ValidationError({"product": "Товар недоступен"})

        if product.in_stock < quantity:
            raise serializers.ValidationError(
                {"quantity": f"Недостаточно товара на складе. Доступно: {product.in_stock}"}
            )

        data['product_obj'] = product
        return data


# ============================================================
# OrderSerializer
# ============================================================

class OrderSerializer(serializers.ModelSerializer):
    user_detail = UserSerializer(source='user', read_only=True)
    items = OrderItemSerializer(many=True, read_only=True)
    total_products = serializers.SerializerMethodField()
    products = OrderItemCreateSerializer(many=True, write_only=True)

    class Meta:
        model = Order
        fields = [
            'id',
            'user_detail',
            'total_price',
            'created_at',
            'products',
            'items',
            'total_products'
        ]
        read_only_fields = ['total_price', 'created_at']

    def get_total_products(self, obj):
        return obj.items.count()

    def create(self, validated_data):
        products_data = validated_data.pop('products')
        user = self.context['request'].user

        order = Order.objects.create(user=user, total_price=0)

        total = 0
        for item_data in products_data:
            product = item_data['product_obj']
            quantity = item_data['quantity']
            price = item_data.get('price', product.price)

            OrderItem.objects.create(
                order=order,
                product=product,
                quantity=quantity,
                price=price
            )

            product.in_stock -= quantity
            product.save()

            total += price * quantity

        order.total_price = total
        order.save()

        return order


# ============================================================
# RegisterSerializer - ДОБАВЛЕН!
# ============================================================

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    password2 = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'password2']

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError('Пароли не совпадают')
        return attrs

    def create(self, validated_data):
        validated_data.pop('password2')
        return User.objects.create_user(**validated_data)