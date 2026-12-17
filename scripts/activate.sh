# Run from the project root: source scripts/activate.sh (Bash or zsh).
_autospark_activate() {
    local autospark_root="$PWD"
    local autospark_java_home=""
    local autospark_legacy_java="$autospark_root/../tools/jdk-21.0.13+9/Contents/Home"

    if [ ! -f "$autospark_root/pyproject.toml" ] || [ ! -d "$autospark_root/src/autospark" ]; then
        printf '%s\n' 'AutoSpark: run source scripts/activate.sh from the project root.' >&2
        return 1
    fi
    if [ ! -f "$autospark_root/.venv/bin/activate" ] || [ ! -x "$autospark_root/.venv/bin/python" ]; then
        printf '%s\n' 'AutoSpark: .venv is missing or incomplete. Follow the Python setup in README.md first.' >&2
        return 1
    fi

    if [ -n "${JAVA_HOME:-}" ] && [ -x "$JAVA_HOME/bin/java" ]; then
        autospark_java_home="$JAVA_HOME"
    elif [ "$(uname -s)" = Darwin ]; then
        # Preserve the original local macOS setup when that sibling JDK exists.
        if [ -x "$autospark_legacy_java/bin/java" ]; then
            autospark_java_home="$autospark_legacy_java"
        elif [ -x /usr/libexec/java_home ]; then
            autospark_java_home="$(/usr/libexec/java_home -v 21 2>/dev/null)" || autospark_java_home=""
            if [ -z "$autospark_java_home" ]; then
                autospark_java_home="$(/usr/libexec/java_home -v 17 2>/dev/null)" || autospark_java_home=""
            fi
        fi
    fi
    if [ -z "$autospark_java_home" ] && command -v java >/dev/null 2>&1; then
        # Ask Java for its real home; PATH may point to a symlink or a launcher.
        autospark_java_home="$(java -XshowSettings:properties -version 2>&1 | sed -n 's/^[[:space:]]*java\.home = //p' | head -n 1)"
    fi
    if [ -z "$autospark_java_home" ] || [ ! -x "$autospark_java_home/bin/java" ]; then
        printf '%s\n' 'AutoSpark: Java was not found. Install JDK 21 or 17 and set JAVA_HOME to its installation directory.' >&2
        return 1
    fi

    source "$autospark_root/.venv/bin/activate" || return 1
    export JAVA_HOME="$autospark_java_home"
    export PATH="$JAVA_HOME/bin:$PATH"
    # Use the project's installed PySpark rather than a separate Spark download.
    unset SPARK_HOME
    # Explicit project imports also work when macOS hides editable .pth files.
    export PYTHONPATH="$autospark_root/src"
}

if _autospark_activate; then
    unset -f _autospark_activate
else
    unset -f _autospark_activate
    return 1
fi
