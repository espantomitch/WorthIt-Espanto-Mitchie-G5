import os
from decimal import Decimal
from uuid import NAMESPACE_URL, uuid5

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from products.models import Comparison, ComparisonItem, Product


def demo_key(name):
    return uuid5(NAMESPACE_URL, f"https://github.com/espantomitch/WorthIt-Espanto-Mitchie-G5/demo/{name}")


def demo_account(username, password, *, staff):
    user_model = get_user_model()
    email = f"{username}@example.test"
    user = user_model.objects.select_for_update().filter(username=username).first()
    if user is None:
        candidate = user_model(username=username, email=email, is_staff=staff)
        try:
            validate_password(password, candidate)
        except ValidationError as error:
            raise CommandError(f"Invalid password for {username}: {' '.join(error.messages)}") from error
        return user_model.objects.create_user(username, email, password, is_staff=staff)

    if (
        user.email != email or user.is_staff != staff or user.is_superuser
        or not user.is_active or user.groups.exists() or user.user_permissions.exists()
        or not user.check_password(password)
    ):
        raise CommandError(f"Existing account {username} does not match the demo configuration.")
    return user


class Command(BaseCommand):
    help = "Create limited demo accounts and one sample laptop comparison."

    @transaction.atomic
    def handle(self, *args, **options):
        buyer_password = os.getenv("WORTHIT_DEMO_USER_PASSWORD")
        admin_password = os.getenv("WORTHIT_DEMO_ADMIN_PASSWORD")
        if not buyer_password or not admin_password or buyer_password == admin_password:
            raise CommandError("Set distinct WORTHIT_DEMO_USER_PASSWORD and WORTHIT_DEMO_ADMIN_PASSWORD values.")

        buyer = demo_account("worthit_demo_user", buyer_password, staff=False)
        demo_account("worthit_demo_admin", admin_password, staff=True)
        comparison, created = Comparison.objects.get_or_create(
            owner=buyer,
            submission_id=demo_key("laptops"),
            defaults={"title": "Study laptop shortlist"},
        )
        if created:
            samples = [
                ("Campus 14", "24995.00", {"RAM": "8 GB", "Storage": "512 GB SSD", "Weight": "1.45 kg"}),
                ("Studio 14", "32995.00", {"RAM": "16 GB", "Storage": "512 GB SSD", "Weight": "1.30 kg"}),
                ("Travel 13", "37995.00", {"RAM": "16 GB", "Storage": "1 TB SSD", "Battery": "65 Wh"}),
            ]
            items = []
            for position, (name, price, specifications) in enumerate(samples, start=1):
                fields = {
                    "name": name,
                    "category": "Computers",
                    "product_type": "Laptop",
                    "price": Decimal(price),
                    "specifications": specifications,
                }
                product, _ = Product.objects.get_or_create(
                    owner=buyer,
                    submission_id=demo_key(name),
                    defaults=fields,
                )
                items.append(ComparisonItem(
                    comparison=comparison,
                    product=product,
                    position=position,
                    **{field: getattr(product, field) for field in fields},
                ))
            ComparisonItem.objects.bulk_create(items)
        self.stdout.write(self.style.SUCCESS("WorthIt demo accounts and data are ready."))
