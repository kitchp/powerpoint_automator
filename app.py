import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from pca_generator.core import main


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Automated Meta PCA Draft Generator")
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
        help="Path to PCA template .pptx. Leave unset to use sample template.",
    )
    args = parser.parse_args()

    main(campaign_name=args.campaign_name, template_input=args.template_path)
