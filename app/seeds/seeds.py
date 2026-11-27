from sqlalchemy.orm import Session

from app.models.category import Category
from app.models.profile import Profile


def populate_categories(db: Session) -> None:
    count = db.query(Category).count()
    if count:
        return
    categories = [
        Category(name="Saúde", color="#FF0000"),
        Category(name="Estudos", color="#00FF00"),
        Category(name="Casa", color="#0000FF"),
        Category(name="Mente", color="#FFFF00"),
        Category(name="Finanças", color="#FF00FF"),
    ]
    db.add_all(categories)
    db.commit()


def populate_profile(db: Session) -> None:
    count = db.query(Profile).count()
    if count:
        return
    profile = Profile(name="Alex")
    db.add(profile)
    db.commit()
