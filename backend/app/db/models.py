"""Central registry for all SQLAlchemy ORM models.

Import this module before configuring SQLAlchemy mappers
or accessing Base.metadata.
"""

from app.modules.catalogue import models as catalogue_models
from app.modules.locations import models as location_models
from app.modules.materials import models as material_models
from app.modules.merchants import models as merchant_models
from app.modules.recommendations import models as recommendation_models
