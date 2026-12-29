import shutil

from support.environment import run


def compile_case(source, work, env, expected=0, passes=1):
    """Use extra passes explicitly for references, contents and slide navigation."""
    if source != work / source.name:
        shutil.copyfile(source, work / source.name)
    command = ["xelatex", "-halt-on-error", "-interaction=nonstopmode", source.name]
    output = run(command, work, env, expected)
    if expected == 0:
        for _ in range(1, passes):
            output = run(command, work, env)
    return output
