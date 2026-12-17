from tests.models import RepositoryItem


def make_repository_item(name="test"):
    return RepositoryItem(name=name)


# TODO: Add make_user once the User model and its required fields are finalized.
# TODO: Add make_trail once the Trail model and its required fields are finalized.