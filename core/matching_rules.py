from dataclasses import dataclass

@dataclass(frozen=True)
class MatchingRules:
    primary_key: str = "unique_id"
    columns: tuple[str, ...] | None = None
    minimum_matches: int | None = None

    def matches(self, existing: dict, incoming: dict) -> bool:
        # Generated IDs are not part of equality. By default compare every
        # supplied data column; database-only defaults are left alone.
        columns = self.columns if self.columns is not None else tuple(
            column for column in incoming if column != self.primary_key
        )
        if not columns:
            raise ValueError("At least one data column is required for matching")
        required = self.minimum_matches if self.minimum_matches is not None else len(columns)
        if not 1 <= required <= len(columns):
            raise ValueError("minimum_matches must be between 1 and the number of columns")
        if any(column not in incoming for column in columns):
            raise ValueError("Incoming row is missing a matching column")
        count = sum(column in existing and existing[column] == incoming[column] for column in columns)
        return count >= required


DEFAULT_RULES = MatchingRules()
MEMBER_RULES = MatchingRules(
    columns=("first_name", "last_name", "email", "phone_number"),
    minimum_matches=3
)

# Add table-specific rules here as the other schemas are defined.
TABLE_RULES = {
    "member": MEMBER_RULES,
    "members": MEMBER_RULES,
}
