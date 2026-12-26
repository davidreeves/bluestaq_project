from uuid import UUID, uuid4

from app.domain.errors import DuplicateUser, Forbidden, MembershipIsAutomatic, NotFound
from app.domain.models import DefaultTeam, Member, Page, Role, Team, TeamMembership, User
from app.domain.ports import TeamRepository, UserRepository


class TeamService:
    def __init__(
        self, users: UserRepository, teams: TeamRepository, default_team: DefaultTeam | None
    ) -> None:
        self._users = users
        self._teams = teams
        self._default_team = default_team

    def create(self, user_id: UUID, name: str) -> Team:
        if self._default_team is not None:
            raise Forbidden("This deployment serves a single team.")
        team = Team(uuid4(), name)
        self._teams.create(team, user_id)
        return team

    def teams_of(self, user_id: UUID) -> tuple[TeamMembership, ...]:
        return self._teams.teams_of(user_id)

    def members(self, user_id: UUID, team_id: UUID, *, limit: int, offset: int) -> Page[Member]:
        self._require_member(user_id, team_id)
        return self._teams.members(team_id, limit=limit, offset=offset)

    def add_member(self, user_id: UUID, team_id: UUID, email: str, role: Role) -> Member:
        """Add someone by email, whether or not they have ever signed in."""
        self._require_admin(user_id, team_id)
        user = self._find_or_create(email.lower())
        self._teams.add_member(team_id, user.id, role)
        return Member(user, role)

    def change_role(self, user_id: UUID, team_id: UUID, member_id: UUID, role: Role) -> Member:
        self._require_admin(user_id, team_id)
        self._teams.change_role(team_id, member_id, role)
        member = self._users.get(member_id)
        if member is None:
            raise NotFound("Member not found.")
        return Member(member, role)

    def remove_member(self, user_id: UUID, team_id: UUID, member_id: UUID) -> None:
        self._require_admin(user_id, team_id)
        if self._default_team is not None and team_id == DefaultTeam.ID:
            raise MembershipIsAutomatic(
                "Everyone who can sign in belongs to this team. "
                "Remove their access at the identity provider instead."
            )
        self._teams.remove_member(team_id, member_id)

    def _find_or_create(self, email: str) -> User:
        existing = self._users.get_by_email(email)
        if existing is not None:
            return existing
        user = User(uuid4(), email)
        try:
            self._users.add(user)
        except DuplicateUser:  # someone else added them a moment ago
            winner = self._users.get_by_email(email)
            if winner is None:
                raise
            return winner
        return user

    def _require_member(self, user_id: UUID, team_id: UUID) -> Role:
        role = self._teams.role_of(team_id, user_id)
        if role is None:
            raise NotFound("Team not found.")
        return role

    def _require_admin(self, user_id: UUID, team_id: UUID) -> None:
        if self._require_member(user_id, team_id) is not Role.ADMIN:
            raise Forbidden("Only a team admin can manage members.")
