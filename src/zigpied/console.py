
import io, ast
import traceback

from contextlib import redirect_stderr, redirect_stdout

class Console:

    def __init__(self, context=None):
        self.namespace = dict()
        if context is not None:
            self.namespace.update(context)

    def compile(self, source, filename='<console>', variable='_result'):
        tree = ast.parse(source, filename=filename, mode='exec')

        # add assignment to result variable if last item is an expression
        if tree.body and isinstance(tree.body[-1], ast.Expr):
            expr = tree.body[-1]
            assign = ast.Assign(
                targets=[ast.Name(id=variable, ctx=ast.Store())],
                value=expr.value)

            ast.copy_location(assign, expr)
            ast.fix_missing_locations(assign)

            tree.body[-1] = assign
        return compile(tree, filename, 'exec')

    def run(self, source):
        buffer = io.StringIO()

        try:
            snippet = self.compile(source)
            with redirect_stdout(buffer), redirect_stderr(buffer):
                exec(snippet, self.namespace)

            result = self.namespace.pop('_result', None)
            if result is not None:
                buffer.write(str(result))
        except Exception:
            buffer.write(traceback.format_exc())

        return buffer.getvalue()
