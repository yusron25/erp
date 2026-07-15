from rest_framework.routers import DefaultRouter

from .views import (
    DepartmentViewSet,
    EmployeeDocumentViewSet,
    EmployeeViewSet,
    PositionViewSet,
    ReimbursementViewSet,
)

router = DefaultRouter()
router.register("departments", DepartmentViewSet)
router.register("positions", PositionViewSet)
router.register("employees", EmployeeViewSet)
router.register("reimbursements", ReimbursementViewSet)

urlpatterns = router.urls
