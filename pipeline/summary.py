import logging

from pipeline.models import AnalysisResult, ProcessResult

log = logging.getLogger(__name__)

_WIDTH = 58


class SummaryPrinter:
    """Formats and prints ProcessResult summaries to stdout via logging."""

    def print_result(self, result: ProcessResult) -> None:
        if result.success:
            self._print_success(result)
        else:
            self._print_failure(result)

    def print_columns(self, analysis: AnalysisResult) -> None:
        log.info("[%s] Columns:", analysis.source_path.name)
        for col in analysis.columns:
            nullable = " (nullable)" if col.nullable else ""
            log.info("  %-32s %s%s", col.name, col.pg_type, nullable)

    # ── Private ───────────────────────────────────────────────────────────────

    @staticmethod
    def _print_success(result: ProcessResult) -> None:
        fname = result.analysis.source_path.name
        print()
        print("┌" + "─" * _WIDTH + "┐")
        print(f"│  ✔  SUMMARY  ›  {fname:<{_WIDTH - 16}}│")
        print("├" + "─" * _WIDTH + "┤")
        print(f"│  Table    : {result.table_name:<{_WIDTH - 13}}│")
        print(f"│  Columns  : {len(result.analysis.columns):<{_WIDTH - 13}}│")
        print(f"│  Inserted : {result.rows_inserted:<{_WIDTH - 13}}│")
        print(f"│  Failed   : {result.rows_failed:<{_WIDTH - 13}}│")
        print(f"│  Duration : {result.duration_seconds:.2f}s{'':<{_WIDTH - 16}}│")
        print("└" + "─" * _WIDTH + "┘")
        print()

    @staticmethod
    def _print_failure(result: ProcessResult) -> None:
        fname = result.analysis.source_path.name
        print()
        print("┌" + "─" * _WIDTH + "┐")
        print(f"│  ✘  FAILED  ›  {fname:<{_WIDTH - 16}}│")
        print("├" + "─" * _WIDTH + "┤")
        err = result.error or "unknown error"
        # word-wrap the error message to fit the box
        while err:
            chunk, err = err[:_WIDTH - 13], err[_WIDTH - 13:]
            print(f"│  Error    : {chunk:<{_WIDTH - 13}}│")
        print("└" + "─" * _WIDTH + "┘")
        print()
