import argparse
import asyncio
from sqlalchemy import select
from .database import SessionLocal
from .models import Branch, Role, User
from .security import hash_password


async def bootstrap(branch_name: str, branch_code: str, email: str, full_name: str, password: str):
    async with SessionLocal() as db:
        if await db.scalar(select(User.id).where(User.email == email.lower())):
            raise SystemExit("A user with that email already exists")
        branch = await db.scalar(select(Branch).where(Branch.code == branch_code.upper()))
        if not branch:
            branch = Branch(name=branch_name, code=branch_code.upper())
            db.add(branch)
            await db.flush()
        db.add(User(branch_id=branch.id, email=email.lower(), full_name=full_name, password_hash=hash_password(password), role=Role.super_admin))
        await db.commit()
        print(f"Created super admin {email.lower()} for branch {branch.code}")


def main():
    parser = argparse.ArgumentParser(description="Create the first ERP branch and super admin")
    parser.add_argument("--branch-name", required=True)
    parser.add_argument("--branch-code", required=True)
    parser.add_argument("--email", required=True)
    parser.add_argument("--full-name", required=True)
    parser.add_argument("--password", required=True)
    args = parser.parse_args()
    if len(args.password) < 12:
        raise SystemExit("Bootstrap password must contain at least 12 characters")
    asyncio.run(bootstrap(args.branch_name, args.branch_code, args.email, args.full_name, args.password))


if __name__ == "__main__":
    main()
