# List the available commands.
help:
    @just --list

# Check the Python and Git requirements.
doctor:
    @python3 -B -c 'import sys; print("Python", sys.version.split()[0]); sys.version_info >= (3, 11) or sys.exit("Python 3.11 or newer is required")'
    @git --version

# Check records, links and generated files without writing.
check:
    python3 -B motion.py check

# Run the offline test suite.
test:
    python3 -B -m unittest discover -s tests -v

# Run both offline checks against the current checkout.
ci: check test

# Regenerate the static pages and catalogue.
build:
    python3 -B motion.py build

# Show the contributor CLI and its subcommands.
run:
    python3 -B motion.py --help

# Serve the checked site locally until Ctrl-C.
dev:
    python3 -B motion.py preview
