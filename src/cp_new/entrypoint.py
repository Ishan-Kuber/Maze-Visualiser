"""Entry point for PATHFINDER.

Usage:
    python -m cp_new.entrypoint --workspace <name>

Supported <name> values: maze, graph, tree, ds.
The function currently only prints the selected workspace name;
actual UI launch will be added later.
"""

import argparse

def main() -> None:
    parser = argparse.ArgumentParser(description="PATHFINDER entry point")
    parser.add_argument(
        "--workspace",
        choices=["maze", "graph", "tree", "ds"],
        required=True,
        help="Select the workspace to launch",
    )
    args = parser.parse_args()
    print(f"[PATHFINDER] Selected workspace: {args.workspace}")
    # Future: import and run the corresponding UI workspace module

if __name__ == "__main__":
    main()
