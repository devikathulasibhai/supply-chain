"""Catalogue of the Kaggle "Brazilian E-Commerce Public Dataset by Olist".

https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce

Each CSV is loaded as-is into one table prefixed ``olist_``, so the raw source
stays separate from the application's own tables. Column names match the CSV
headers exactly, including the source's misspellings (``product_name_lenght``).
Zip code prefixes are TEXT so leading zeros survive.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Table:
    name: str
    csv_file: str
    columns: tuple[tuple[str, str], ...]  # (column name, SQLite type)
    primary_key: tuple[str, ...] = ()
    indexes: tuple[str, ...] = ()

    @property
    def column_names(self) -> list[str]:
        return [name for name, _ in self.columns]


TABLES: tuple[Table, ...] = (
    Table(
        name="olist_customers",
        csv_file="olist_customers_dataset.csv",
        columns=(
            ("customer_id", "TEXT"),
            ("customer_unique_id", "TEXT"),
            ("customer_zip_code_prefix", "TEXT"),
            ("customer_city", "TEXT"),
            ("customer_state", "TEXT"),
        ),
        primary_key=("customer_id",),
        indexes=("customer_unique_id",),
    ),
    Table(
        name="olist_geolocation",
        csv_file="olist_geolocation_dataset.csv",
        columns=(
            ("geolocation_zip_code_prefix", "TEXT"),
            ("geolocation_lat", "REAL"),
            ("geolocation_lng", "REAL"),
            ("geolocation_city", "TEXT"),
            ("geolocation_state", "TEXT"),
        ),
        indexes=("geolocation_zip_code_prefix",),
    ),
    Table(
        name="olist_orders",
        csv_file="olist_orders_dataset.csv",
        columns=(
            ("order_id", "TEXT"),
            ("customer_id", "TEXT"),
            ("order_status", "TEXT"),
            ("order_purchase_timestamp", "TEXT"),
            ("order_approved_at", "TEXT"),
            ("order_delivered_carrier_date", "TEXT"),
            ("order_delivered_customer_date", "TEXT"),
            ("order_estimated_delivery_date", "TEXT"),
        ),
        primary_key=("order_id",),
        indexes=("customer_id", "order_status", "order_purchase_timestamp"),
    ),
    Table(
        name="olist_order_items",
        csv_file="olist_order_items_dataset.csv",
        columns=(
            ("order_id", "TEXT"),
            ("order_item_id", "INTEGER"),
            ("product_id", "TEXT"),
            ("seller_id", "TEXT"),
            ("shipping_limit_date", "TEXT"),
            ("price", "REAL"),
            ("freight_value", "REAL"),
        ),
        primary_key=("order_id", "order_item_id"),
        indexes=("product_id", "seller_id"),
    ),
    Table(
        name="olist_order_payments",
        csv_file="olist_order_payments_dataset.csv",
        columns=(
            ("order_id", "TEXT"),
            ("payment_sequential", "INTEGER"),
            ("payment_type", "TEXT"),
            ("payment_installments", "INTEGER"),
            ("payment_value", "REAL"),
        ),
        primary_key=("order_id", "payment_sequential"),
    ),
    Table(
        # review_id is not unique in the source data, so there is no primary key.
        name="olist_order_reviews",
        csv_file="olist_order_reviews_dataset.csv",
        columns=(
            ("review_id", "TEXT"),
            ("order_id", "TEXT"),
            ("review_score", "INTEGER"),
            ("review_comment_title", "TEXT"),
            ("review_comment_message", "TEXT"),
            ("review_creation_date", "TEXT"),
            ("review_answer_timestamp", "TEXT"),
        ),
        indexes=("review_id", "order_id"),
    ),
    Table(
        name="olist_products",
        csv_file="olist_products_dataset.csv",
        columns=(
            ("product_id", "TEXT"),
            ("product_category_name", "TEXT"),
            ("product_name_lenght", "INTEGER"),
            ("product_description_lenght", "INTEGER"),
            ("product_photos_qty", "INTEGER"),
            ("product_weight_g", "INTEGER"),
            ("product_length_cm", "INTEGER"),
            ("product_height_cm", "INTEGER"),
            ("product_width_cm", "INTEGER"),
        ),
        primary_key=("product_id",),
        indexes=("product_category_name",),
    ),
    Table(
        name="olist_sellers",
        csv_file="olist_sellers_dataset.csv",
        columns=(
            ("seller_id", "TEXT"),
            ("seller_zip_code_prefix", "TEXT"),
            ("seller_city", "TEXT"),
            ("seller_state", "TEXT"),
        ),
        primary_key=("seller_id",),
    ),
    Table(
        name="olist_product_category_name_translation",
        csv_file="product_category_name_translation.csv",
        columns=(
            ("product_category_name", "TEXT"),
            ("product_category_name_english", "TEXT"),
        ),
        primary_key=("product_category_name",),
    ),
)
