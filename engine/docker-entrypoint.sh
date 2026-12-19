#!/bin/sh
set -e

# Migracije pokreće samo server; worker, pytest i flask komande ih preskaču.
case "$*" in
  gunicorn*|"python wsgi.py")
    flask --app app db upgrade
    ;;
esac

exec "$@"
