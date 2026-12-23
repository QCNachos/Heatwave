"""Allow the public service to run without the devnet and simulation dependencies."""


def create_app():
    from heatwave.web import create_app as create_lab

    return create_lab()


__all__ = ["create_app"]
