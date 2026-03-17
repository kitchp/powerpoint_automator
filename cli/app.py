"""CLI entry point -- calls services directly (no HTTP needed).

For environments where a running API server isn't practical, this calls the
backend services in-process using LocalStorage.
"""

import argparse
import sys
from datetime import datetime

from backend import config
from backend.services import data_service, generation_service
from backend.storage.local import LocalStorage


def main() -> None:
    parser = argparse.ArgumentParser(description="Automated Meta PCA Draft Generator (CLI)")
    parser.add_argument(
        "--campaign-name",
        type=str,
        default=None,
        help="Campaign name, e.g. Q3_Brand_Awareness_Campaign",
    )
    parser.add_argument(
        "--template-path",
        type=str,
        default=None,
        help="Path to PCA template .pptx. Leave unset for sample template.",
    )
    args = parser.parse_args()

    if args.campaign_name is None:
        campaign_name = input("Enter Campaign Name (e.g., Q3_Brand_Awareness_Campaign): ").strip()
    else:
        campaign_name = args.campaign_name.strip()

    if not campaign_name:
        print("Error: Campaign name cannot be empty.", file=sys.stderr)
        sys.exit(1)

    template_path = args.template_path.strip() if args.template_path else None
    if template_path and (template_path.startswith("http://") or template_path.startswith("https://")):
        print("Error: URL template loading is not supported. Provide a local path.", file=sys.stderr)
        sys.exit(1)

    storage = LocalStorage(config.DRIVE_SIM_ROOT, config.OUTPUT_ROOT)

    if not storage.campaign_exists(campaign_name):
        print(f"Campaign '{campaign_name}' not found. Creating sample data...")
        use_sample = True
    else:
        use_sample = False

    result = generation_service.generate_pca_draft(
        campaign_name=campaign_name,
        storage=storage,
        template_path=template_path,
        use_sample_data=use_sample,
    )

    if not result.is_valid:
        print("WARNING: Draft validation failed. Review placeholders/data.", file=sys.stderr)

    print(f"\nDraft generated successfully.")
    print(f"Output file: {result.output_key}")
    print(f"Charts dir:  {result.chart_dir}")
    print(f"Timestamp:   {datetime.now().isoformat(timespec='seconds')}")


if __name__ == "__main__":
    main()
