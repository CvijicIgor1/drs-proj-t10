from app.extensions import db


class Massif(db.Model):
    """Planinski masiv. Posebna tabela, da bi izveštaj o najposećenijem masivu bio tačan."""

    __tablename__ = "massifs"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False, unique=True)

    def __repr__(self):
        return f"<Massif {self.id} {self.name!r}>"
