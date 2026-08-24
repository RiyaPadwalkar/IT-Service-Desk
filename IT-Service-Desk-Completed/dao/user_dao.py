from config.database import db
from models.role import Role
from models.user import User


class UserDAO:

    def get_by_email(self, email):
        return db.session.execute(
            db.select(User).where(User.email == email)
        ).scalar_one_or_none()

    def get_by_id(self, user_id):
        return db.session.get(User, user_id)

    def get_role_by_name(self, role_name):
        return db.session.execute(
            db.select(Role).where(Role.name == role_name)
        ).scalar_one_or_none()

    def get_agents(self):
        return db.session.execute(
            db.select(User)
            .join(Role)
            .where(
                Role.name == "agent",
                User.is_active.is_(True),
            )
            .order_by(User.name)
        ).scalars().all()

    def save(self, user):
        db.session.add(user)
        db.session.commit()
        return user
