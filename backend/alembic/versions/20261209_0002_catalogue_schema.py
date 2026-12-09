"""Add catalogue entities and extend material claims with evidence.

Revision ID: 0002
Revises: 0001
"""

from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("products", sa.Column("category", sa.String(length=100), nullable=True))
    op.add_column("products", sa.Column("brand", sa.String(length=160), nullable=True))

    op.create_table(
        "product_images",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("product_id", sa.UUID(), nullable=False),
        sa.Column("image_url", sa.Text(), nullable=False),
        sa.Column("alt_text", sa.String(length=255), nullable=True),
        sa.Column("position", sa.Integer(), server_default="0", nullable=False),
        sa.CheckConstraint("position >= 0", name="ck_product_images_position_nonnegative"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("product_id", "image_url", name="uq_product_images_product_url"),
    )

    op.create_table(
        "merchants",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("website", sa.Text(), nullable=True),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("city", sa.String(length=120), nullable=True),
        sa.Column("region", sa.String(length=120), nullable=True),
        sa.Column("country", sa.String(length=120), nullable=True),
        sa.Column("latitude", sa.Numeric(9, 6), nullable=True),
        sa.Column("longitude", sa.Numeric(9, 6), nullable=True),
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
            name="ck_merchants_coordinates_valid",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_merchants_name", "merchants", ["name"], unique=False)
    op.create_index(
        "ix_merchants_country_region_city",
        "merchants",
        ["country", "region", "city"],
        unique=False,
    )

    op.create_table(
        "product_listings",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("product_id", sa.UUID(), nullable=False),
        sa.Column("merchant_id", sa.UUID(), nullable=False),
        sa.Column("price_minor", sa.Integer(), nullable=True),
        sa.Column("currency", sa.String(length=3), server_default="NGN", nullable=False),
        sa.Column("availability", sa.String(length=20), server_default="unknown", nullable=False),
        sa.Column("product_url", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "price_minor IS NULL OR price_minor >= 0",
            name="ck_product_listings_price_nonnegative",
        ),
        sa.CheckConstraint("length(currency) = 3", name="ck_product_listings_currency_length"),
        sa.CheckConstraint(
            "availability IN ('in_stock', 'out_of_stock', 'preorder', 'unknown')",
            name="ck_product_listings_availability",
        ),
        sa.ForeignKeyConstraint(["merchant_id"], ["merchants.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "merchant_id", "product_url", name="uq_product_listings_merchant_url"
        ),
    )
    op.create_index(
        "ix_product_listings_product_availability",
        "product_listings",
        ["product_id", "availability"],
        unique=False,
    )

    op.create_table(
        "materials",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_materials_normalized_name",
        "materials",
        [sa.text("lower(trim(name))")],
        unique=True,
    )

    op.add_column("material_claims", sa.Column("material_id", sa.UUID(), nullable=True))
    op.add_column("material_claims", sa.Column("raw_evidence", sa.Text(), nullable=True))
    op.add_column(
        "material_claims",
        sa.Column("evidence_type", sa.String(length=40), server_default="legacy_claim", nullable=False),
    )
    op.add_column("material_claims", sa.Column("confidence", sa.Numeric(4, 3), nullable=True))
    op.add_column(
        "material_claims",
        sa.Column(
            "retrieved_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )

    op.execute(
        """
        INSERT INTO materials (id, name, created_at)
        SELECT gen_random_uuid(), normalized.name, now()
        FROM (
            SELECT DISTINCT trim(material_name) AS name
            FROM material_claims
        ) AS normalized
        ON CONFLICT DO NOTHING
        """
    )
    op.execute(
        """
        UPDATE material_claims AS claim
        SET material_id = material.id
        FROM materials AS material
        WHERE lower(trim(claim.material_name)) = lower(trim(material.name))
        """
    )
    op.alter_column("material_claims", "material_id", nullable=False)
    op.create_foreign_key(
        "fk_material_claims_material_id_materials",
        "material_claims",
        "materials",
        ["material_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_check_constraint(
        "ck_material_claims_percentage_range",
        "material_claims",
        "percentage IS NULL OR (percentage >= 0 AND percentage <= 100)",
    )
    op.create_check_constraint(
        "ck_material_claims_confidence_range",
        "material_claims",
        "confidence IS NULL OR (confidence >= 0 AND confidence <= 1)",
    )
    op.create_check_constraint(
        "ck_material_claims_evidence_type",
        "material_claims",
        "evidence_type IN "
        "('manufacturer_label', 'retailer_description', 'manual_verification', "
        "'ai_guess', 'legacy_claim', 'other')",
    )
    op.create_check_constraint(
        "ck_material_claims_ai_guess_unverified",
        "material_claims",
        "NOT (evidence_type = 'ai_guess' AND verification_status = 'verified')",
    )
    op.create_index("ix_material_claims_product_id", "material_claims", ["product_id"])
    op.create_index("ix_material_claims_material_id", "material_claims", ["material_id"])
    op.create_index("ix_material_claims_retrieved_at", "material_claims", ["retrieved_at"])


def downgrade() -> None:
    op.drop_index("ix_material_claims_retrieved_at", table_name="material_claims")
    op.drop_index("ix_material_claims_material_id", table_name="material_claims")
    op.drop_index("ix_material_claims_product_id", table_name="material_claims")
    op.drop_constraint(
        "ck_material_claims_ai_guess_unverified", "material_claims", type_="check"
    )
    op.drop_constraint("ck_material_claims_evidence_type", "material_claims", type_="check")
    op.drop_constraint("ck_material_claims_confidence_range", "material_claims", type_="check")
    op.drop_constraint("ck_material_claims_percentage_range", "material_claims", type_="check")
    op.drop_constraint(
        "fk_material_claims_material_id_materials", "material_claims", type_="foreignkey"
    )
    op.drop_column("material_claims", "retrieved_at")
    op.drop_column("material_claims", "confidence")
    op.drop_column("material_claims", "evidence_type")
    op.drop_column("material_claims", "raw_evidence")
    op.drop_column("material_claims", "material_id")

    op.drop_index("uq_materials_normalized_name", table_name="materials")
    op.drop_table("materials")
    op.drop_index("ix_product_listings_product_availability", table_name="product_listings")
    op.drop_table("product_listings")
    op.drop_index("ix_merchants_country_region_city", table_name="merchants")
    op.drop_index("ix_merchants_name", table_name="merchants")
    op.drop_table("merchants")
    op.drop_table("product_images")
    op.drop_column("products", "brand")
    op.drop_column("products", "category")
