"""Adds demo data, using the same services as the API: python -m app.dev.seed

Alice (admin) and Bob share a team. Carol is not in it.
"""

from app.config import Settings
from app.dev.token import issue
from app.domain.models import NoteDraft, Role, User
from app.main import create_services, create_verifier


def main() -> None:
    settings = Settings()  # type: ignore[call-arg]
    services = create_services(settings)
    verifier = create_verifier(settings)

    def sign_in(name: str) -> User:
        return services.users.authenticate(verifier.verify(issue(settings, name)))

    alice, bob, _carol = sign_in("alice"), sign_in("bob"), sign_in("carol")
    if services.teams.teams_of(alice.id):
        print("Demo data is already there.")
        return

    team = services.teams.create(alice.id, "Platform")
    services.teams.add_member(alice.id, team.id, bob.email, Role.MEMBER)
    services.notes.create(alice.id, NoteDraft("Ideas", "Only Alice can see this."))
    runbook = services.notes.create(
        alice.id, NoteDraft("Deploy runbook", "1. Tell the team.", ("ops",), team.id)
    )
    services.comments.add(bob.id, runbook.id, "Should we add a rollback step?")
    print("Added alice (admin) and bob to the Platform team, and carol to no team.")


if __name__ == "__main__":
    main()
