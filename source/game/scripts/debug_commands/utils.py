_debugClass = None


def set_debug_class(debug_class):
    global _debugClass
    _debugClass = debug_class


def add_multiple_lines_to_log(lines: str):


    for line in lines.split("\n"):
        _debugClass.push_line(line.strip())


def add_output_line_to_log(line: str):


    _debugClass.push_line(line)
