
def Scanner(repository, discoverer=None):
    from .scanner import Scanner
    if discoverer is None:
        return Scanner(repository)
    return Scanner(repository, discoverer)

def Sinocare(address):
    from .scales import Sinocare
    return Sinocare(address)
