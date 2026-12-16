
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

PIPELINE_STEPS = [
    ("Generate Bronze data", "pipelines/generators/generate_claims.py"),
    ("Transform Bronze to Silver", "pipelines/silver/transform_claims.py"),
    ("Verify Silver data quality", "pipelines/silver/verify_silver.py"),
    ("Generate Gold flags and summaries", "pipelines/gold/gold_pipeline.py"),
    ("Load data into PostgreSQL", "pipelines/load_to_postgres.py"),
]


def run_step(name, script):
    print(f"\n{'=' * 60}")
    print(f"STARTING: {name}")
    print(f"{'=' * 60}")

    subprocess.run(
        [sys.executable, str(ROOT_DIR / script)],
        cwd=ROOT_DIR,
        check=True,
    )

    print(f"COMPLETED: {name}")


def main():
    print("\nSPENDGUARD DATA PIPELINE")
    print("Starting complete pipeline execution...")

    try:
        for name, script in PIPELINE_STEPS:
            run_step(name, script)

        print("\n" + "=" * 60)
        print("SPENDGUARD PIPELINE COMPLETED SUCCESSFULLY")
        print("=" * 60)

    except subprocess.CalledProcessError as error:
        print(f"\nPIPELINE FAILED: {error}")
        sys.exit(error.returncode)


if __name__ == "__main__":
    main()
