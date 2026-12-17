from app.extensions import db


# TODO: Keep this minimal model until the domain models are ready for repository tests.
class RepositoryItem(db.Model):
    __tablename__ = "test_repository_items"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)