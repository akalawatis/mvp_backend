from sqlalchemy.orm import Session

from app.models.category import Category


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
