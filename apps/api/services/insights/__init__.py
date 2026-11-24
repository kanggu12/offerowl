"""The Insights service: the numbers of the Insights view (GET /api/v1/insights), counted from the applications, their
fits, the facts and the interview kits as they are now. Read only: nothing here writes.

Owns: no file. It reads through the services that keep the data: applications (the jobs, their fits and the days of
their stages), profile (the facts and the details) and interview (how far each kit answers its likely questions).

routes.py holds its endpoint, which the gateway gathers.

Offers: summary(api), every number the view draws.
"""
from .insights import summary  # noqa: F401  the view's numbers
from .routes import GET as GET_ROUTES, POST as POST_ROUTES, UPLOADS as UPLOAD_ROUTES  # noqa: F401  its endpoints, which the gateway gathers
