"""Expand the catalogue for fashion taxonomy and physical discovery.

Revision ID: 0004
Revises: 0003
"""

from alembic import op
import sqlalchemy as sa

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


class GeographyPoint(sa.types.UserDefinedType):
    def get_col_spec(self, **kwargs: object) -> str:
        return "geography(POINT,4326)"


def upgrade() -> None:
    op.create_table(
        "product_categories",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("parent_id", sa.UUID(), nullable=True),
        sa.Column(
            "attributes_schema",
            sa.JSON(),
            server_default=sa.text("'{}'"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["parent_id"], ["product_categories.id"], ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_product_categories_parent_id", "product_categories", ["parent_id"]
    )
    op.create_index(
        "uq_product_categories_parent_name",
        "product_categories",
        [
            sa.text("coalesce(parent_id, '00000000-0000-0000-0000-000000000000')"),
            sa.text("lower(name)"),
        ],
        unique=True,
    )
    op.execute(
        """
        INSERT INTO product_categories (id, name, parent_id, attributes_schema)
        SELECT gen_random_uuid(), min(trim(category)), NULL, '{}'::json
        FROM products
        WHERE category IS NOT NULL AND trim(category) <> ''
        GROUP BY lower(trim(category))
        """
    )
    op.add_column("products", sa.Column("category_id", sa.UUID(), nullable=True))
    op.add_column(
        "products",
        sa.Column(
            "attributes",
            sa.JSON(),
            server_default=sa.text("'{}'"),
            nullable=False,
        ),
    )
    op.execute(
        """
        UPDATE products AS product
        SET category_id = category.id
        FROM product_categories AS category
        WHERE product.category IS NOT NULL
          AND lower(trim(product.category)) = lower(trim(category.name))
        """
    )
    op.create_foreign_key(
        "fk_products_category_id_product_categories",
        "products",
        "product_categories",
        ["category_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_products_category_id", "products", ["category_id"])

    op.create_table(
        "merchant_locations",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("merchant_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("city", sa.String(length=120), nullable=True),
        sa.Column("town", sa.String(length=120), nullable=True),
        sa.Column("state", sa.String(length=120), nullable=True),
        sa.Column("country", sa.String(length=120), nullable=True),
        sa.Column("latitude", sa.Numeric(9, 6), nullable=True),
        sa.Column("longitude", sa.Numeric(9, 6), nullable=True),
        sa.Column("location", GeographyPoint(), nullable=True),
        sa.Column("contact_email", sa.String(length=320), nullable=True),
        sa.Column("contact_phone", sa.String(length=40), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "(latitude IS NULL AND longitude IS NULL) OR "
            "(latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180)",
            name="ck_merchant_locations_coordinates_valid",
        ),
        sa.ForeignKeyConstraint(["merchant_id"], ["merchants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_merchant_locations_country_state_city",
        "merchant_locations",
        ["country", "state", "city"],
    )
    op.create_index(
        "ix_merchant_locations_geography",
        "merchant_locations",
        ["location"],
        postgresql_using="gist",
    )
    op.execute(
        """
        INSERT INTO merchant_locations (
            id, merchant_id, name, address, city, state, country, latitude, longitude,
            contact_email, contact_phone, location
        )
        SELECT
            gen_random_uuid(), merchant.id, merchant.name, merchant.address, merchant.city,
            merchant.region, merchant.country, merchant.latitude, merchant.longitude,
            merchant.contact_email, merchant.contact_phone,
            CASE
                WHEN merchant.latitude IS NOT NULL AND merchant.longitude IS NOT NULL
                THEN ST_SetSRID(
                    ST_MakePoint(merchant.longitude, merchant.latitude), 4326
                )::geography
                ELSE NULL
            END
        FROM merchants AS merchant
        WHERE merchant.address IS NOT NULL OR merchant.city IS NOT NULL
           OR merchant.region IS NOT NULL OR merchant.country IS NOT NULL
           OR merchant.latitude IS NOT NULL OR merchant.longitude IS NOT NULL
        """
    )
    for column in ("address", "city", "region", "country", "latitude", "longitude"):
        op.drop_column("merchants", column)

    op.add_column("product_listings", sa.Column("location_id", sa.UUID(), nullable=True))
    op.create_foreign_key(
        "fk_product_listings_location_id_merchant_locations",
        "product_listings",
        "merchant_locations",
        ["location_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "ix_product_listings_location_id", "product_listings", ["location_id"]
    )

    op.add_column("material_claims", sa.Column("component", sa.String(length=120)))
    op.alter_column("material_claims", "source_url", nullable=True)
    op.drop_constraint(
        "ck_material_claims_evidence_type", "material_claims", type_="check"
    )
    op.create_check_constraint(
        "ck_material_claims_evidence_type",
        "material_claims",
        "evidence_type IN "
        "('manufacturer_label', 'manufacturer_specification', 'retailer_description', "
        "'garment_label_ocr', 'merchant_submission', 'manual_verification', "
        "'ai_guess', 'legacy_claim', 'other')",
    )

    op.create_table(
        "product_recommendations",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("product_id", sa.UUID(), nullable=False),
        sa.Column("recommended_product_id", sa.UUID(), nullable=False),
        sa.Column("recommendation_type", sa.String(length=40), nullable=False),
        sa.Column("score", sa.Numeric(4, 3), nullable=True),
        sa.Column("source", sa.String(length=40), server_default="curated", nullable=False),
        sa.Column("rationale", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "score IS NULL OR (score >= 0 AND score <= 1)",
            name="ck_product_recommendations_score_range",
        ),
        sa.CheckConstraint(
            "product_id <> recommended_product_id",
            name="ck_product_recommendations_not_self",
        ),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["recommended_product_id"], ["products.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "product_id",
            "recommended_product_id",
            "recommendation_type",
            name="uq_product_recommendations_pair_type",
        ),
    )
    op.create_index(
        "ix_product_recommendations_product_type",
        "product_recommendations",
        ["product_id", "recommendation_type"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_product_recommendations_product_type",
        table_name="product_recommendations",
    )
    op.drop_table("product_recommendations")

    op.drop_constraint(
        "ck_material_claims_evidence_type", "material_claims", type_="check"
    )
    op.create_check_constraint(
        "ck_material_claims_evidence_type",
        "material_claims",
        "evidence_type IN "
        "('manufacturer_label', 'retailer_description', 'manual_verification', "
        "'ai_guess', 'legacy_claim', 'other')",
    )
    op.alter_column("material_claims", "source_url", nullable=False)
    op.drop_column("material_claims", "component")

    op.drop_index("ix_product_listings_location_id", table_name="product_listings")
    op.drop_constraint(
        "fk_product_listings_location_id_merchant_locations",
        "product_listings",
        type_="foreignkey",
    )
    op.drop_column("product_listings", "location_id")

    op.add_column("merchants", sa.Column("address", sa.Text(), nullable=True))
    op.add_column("merchants", sa.Column("city", sa.String(length=120), nullable=True))
    op.add_column("merchants", sa.Column("region", sa.String(length=120), nullable=True))
    op.add_column("merchants", sa.Column("country", sa.String(length=120), nullable=True))
    op.add_column("merchants", sa.Column("latitude", sa.Numeric(9, 6), nullable=True))
    op.add_column("merchants", sa.Column("longitude", sa.Numeric(9, 6), nullable=True))
    op.execute(
        """
        UPDATE merchants AS merchant
        SET address = location.address,
            city = location.city,
            region = location.state,
            country = location.country,
            latitude = location.latitude,
            longitude = location.longitude
        FROM (
            SELECT DISTINCT ON (merchant_id) *
            FROM merchant_locations
            ORDER BY merchant_id, created_at, id
        ) AS location
        WHERE merchant.id = location.merchant_id
        """
    )
    op.drop_index("ix_merchant_locations_geography", table_name="merchant_locations")
    op.drop_index(
        "ix_merchant_locations_country_state_city", table_name="merchant_locations"
    )
    op.drop_table("merchant_locations")

    op.drop_index("ix_products_category_id", table_name="products")
    op.drop_constraint(
        "fk_products_category_id_product_categories", "products", type_="foreignkey"
    )
    op.drop_column("products", "attributes")
    op.drop_column("products", "category_id")
    op.drop_index("uq_product_categories_parent_name", table_name="product_categories")
    op.drop_index("ix_product_categories_parent_id", table_name="product_categories")
    op.drop_table("product_categories")
