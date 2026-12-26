from contextlib import suppress
from dataclasses import replace
from uuid import uuid4

from app.domain.errors import AlreadyMember, DuplicateUser, IdentityRejected
from app.domain.models import DefaultTeam, Identity, User
from app.domain.ports import TeamRepository, UserRepository


class UserService:
    """Matches the identity in a token to one of our users."""

    def __init__(
        self, users: UserRepository, teams: TeamRepository, default_team: DefaultTeam | None
    ) -> None:
        self._users = users
        self._teams = teams
        self._default_team = default_team

    def authenticate(self, identity: Identity) -> User:
        user = self._users.get_by_subject(identity.subject)
        if user is None:
            user = self._register(identity)
        if self._default_team is not None:
            self._join(self._default_team, user)
        return user

    def _register(self, identity: Identity) -> User:
        # An unverified email could be used to claim someone else's invitation.
        if not identity.email or not identity.email_verified:
            raise IdentityRejected("A verified email address is required.")
        email = identity.email.lower()
        invited = self._users.get_by_email(email)
        try:
            if invited is None:
                user = User(uuid4(), email, identity.name, identity.subject)
                self._users.add(user)
            else:
                user = replace(
                    invited, subject=identity.subject, name=identity.name or invited.name
                )
                self._users.link(user)
        except DuplicateUser:
            # Either a parallel first request won, or another account has this email.
            winner = self._users.get_by_subject(identity.subject)
            if winner is None:
                raise IdentityRejected("This email belongs to another account.") from None
            return winner
        return user

    def _join(self, team: DefaultTeam, user: User) -> None:
        if self._teams.role_of(team.ID, user.id) is None:
            self._teams.ensure(team.as_team())
            with suppress(AlreadyMember):  # a parallel request got there first
                self._teams.add_member(team.ID, user.id, team.role_for(user))
