
def Repository(path):
    from .repository import Repository
    return Repository.open(path)

def Observer(repository):
    from .observer import Observer
    return Observer(repository)