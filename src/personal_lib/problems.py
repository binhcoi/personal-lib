class CatalogProblem(ValueError):
    status = 400

    def __init__(self, message, field=None):
        super().__init__(message)
        self.field = field


class MissingRecord(CatalogProblem):
    status = 404


class ChangedRecord(CatalogProblem):
    status = 409
