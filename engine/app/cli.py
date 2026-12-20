from datetime import date

import click
from flask.cli import with_appcontext

from .models.users import Gender, Role, User
from .repositories.users import UserRepository
from .seed import USERS, report_lines, seed_database
from .utils.db import transaction


@click.command("create-admin")
@click.option("--email", prompt=True)
@click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
@click.option("--first-name", default="Admin", show_default=True)
@click.option("--last-name", default="Administrator", show_default=True)
@with_appcontext
def create_admin(email, password, first_name, last_name):
    """Pravi administratora. Preko API-ja to nije moguće."""
    users = UserRepository()
    email = email.strip().lower()

    if users.email_exists(email):
        raise click.ClickException("Korisnik sa tim imejlom već postoji.")
    if len(password) < 8 or len(password.encode("utf-8")) > 72:
        raise click.ClickException(
            "Lozinka mora imati najmanje 8 karaktera i najviše 72 bajta."
        )

    admin = User(
        first_name=first_name,
        last_name=last_name,
        email=email,
        role=Role.ADMINISTRATOR,
        birth_date=date(1990, 1, 1),
        gender=Gender.DRUGO,
        country="Srbija",
        street="-",
        street_number="0",
    )
    admin.set_password(password)
    with transaction():
        users.add(admin)
    click.echo(f"Administrator {admin.email} je napravljen.")


@click.command("seed")
@click.option("--password", default="Lozinka123", show_default=True,
              help="Lozinka novih probnih naloga.")
@with_appcontext
def seed_command(password):
    """Puni bazu probnim podacima. Može da se ponovi bez duplikata."""
    seed_database(password)

    click.echo("Probni podaci su upisani. Nalozi:")
    for user in USERS:
        click.echo(f"  {user['email']} ({user['role'].value})")
    click.echo(f"Lozinka novih naloga: {password}\n")
    for line in report_lines():
        click.echo(line)
