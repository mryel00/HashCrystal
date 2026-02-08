#!/usr/bin/env python3
import argparse
import sys

from hashcrystal.constants import RenderConfig
from hashcrystal.snowflake_generator import SnowflakeGenerator


def main():
    """Main entry point for the snowflake generator."""
    parser = argparse.ArgumentParser(
        description="Generate unique SVG snowflakes from NixOS configuration hashes"
    )
    parser.add_argument(
        "hash", help="NixOS configuration hash (32 character Nix32 encoded string)"
    )
    parser.add_argument("-o", "--output", help="Output SVG file path (default: stdout)")
    parser.add_argument(
        "-s",
        "--size",
        type=int,
        default=RenderConfig.DEFAULT_SIZE,
        help=f"SVG size in pixels (default: {RenderConfig.DEFAULT_SIZE})",
    )

    args = parser.parse_args()

    try:
        generator = SnowflakeGenerator(args.hash, args.size)
        svg = generator.generate_svg()

        if args.output:
            with open(args.output, "w") as f:
                f.write(svg)
            print(f"Snowflake saved to {args.output}")
        else:
            print(svg)

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
