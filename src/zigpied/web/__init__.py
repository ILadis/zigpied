
def Server():
    from .server import Server
    return Server()

def Handlers():
    import zigpied.web.handlers as Handlers
    return Handlers
