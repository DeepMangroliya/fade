"""Make a model-written query safe to run: one SELECT, allow-listed tables, the advisor's programs only, a row cap."""

from __future__ import annotations

import sqlglot
from sqlglot import exp

from scaffold.shared.exceptions import SqlPolicyError

ALLOWED_TABLES = {"lms_activity", "risk_scores", "learning_events"}
MAX_ROWS = 200


def enforce(sql: str, dataset: str, project: str, program_ids: list[str]) -> str:
    """Return the query rewritten to the policy, or raise ``SqlPolicyError`` saying what broke it."""
    if not program_ids:
        raise SqlPolicyError("you have no programs assigned")
    try:
        statements = sqlglot.parse(sql, read="bigquery")
    except sqlglot.ParseError as exc:
        raise SqlPolicyError(f"not valid SQL: {str(exc)[:120]}") from exc
    if len(statements) != 1 or not isinstance(statements[0], exp.Select):
        raise SqlPolicyError("only a single SELECT is allowed")
    tree = statements[0]
    if any(
        isinstance(n, exp.Insert | exp.Update | exp.Delete | exp.Drop | exp.Create | exp.Merge)
        for n in tree.walk()
    ):
        raise SqlPolicyError("only reading is allowed")
    for table in tree.find_all(exp.Table):
        if table.name not in ALLOWED_TABLES:
            raise SqlPolicyError(f"table {table.name!r} is not available")
        table.set("db", exp.to_identifier(dataset))
        table.set("catalog", exp.to_identifier(project))
    _restrict_programs(tree, program_ids)
    limit = tree.args.get("limit")
    if limit is None or int(limit.expression.name) > MAX_ROWS:
        tree = tree.limit(MAX_ROWS)
    return tree.sql(dialect="bigquery")


def _restrict_programs(select: exp.Select, program_ids: list[str]) -> None:
    """Add ``program_id IN (...)`` for every table each SELECT reads, so no join or subquery widens access."""
    allowed = [exp.Literal.string(p) for p in sorted(program_ids)]
    for scope_select in select.find_all(exp.Select):
        # sqlglot calls the FROM clause "from_" since 30.x; older releases used "from".
        from_clause = scope_select.args.get("from_") or scope_select.args.get("from")
        sources: list[exp.Expression] = [
            s for s in [from_clause, *(scope_select.args.get("joins") or [])] if s
        ]
        for source in sources:
            table = source.this
            if isinstance(table, exp.Table):
                column = exp.column("program_id", table=table.alias_or_name)
                scope_select.where(exp.In(this=column, expressions=[a.copy() for a in allowed]), copy=False)
