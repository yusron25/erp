import { createBrowserRouter, Navigate, Outlet } from "react-router-dom";
import { Center, Loader } from "@mantine/core";
import { useAuth } from "./lib/auth";
import { AppLayout } from "./components/AppLayout";
import LoginPage from "./pages/LoginPage";
import DashboardPage from "./pages/DashboardPage";
import PartnersPage from "./pages/master/PartnersPage";
import ProductsPage from "./pages/master/ProductsPage";
import UnitsPage from "./pages/master/UnitsPage";
import TaxCodesPage from "./pages/master/TaxCodesPage";
import PricingPage from "./pages/master/PricingPage";
import UsersPage from "./pages/master/UsersPage";
import AccountingPage from "./pages/accounting/AccountingPage";
import InvoicingPage from "./pages/invoicing/InvoicingPage";
import PurchasingPage from "./pages/purchasing/PurchasingPage";
import SalesOrderPage from "./pages/sales/SalesOrderPage";
import InventoryPage from "./pages/inventory/InventoryPage";
import ReturnsPage from "./pages/returns/ReturnsPage";
import BpomReportPage from "./pages/bpom/BpomReportPage";
import CustomReportPage from "./pages/reports/CustomReportPage";
import TaxPage from "./pages/tax/TaxPage";
import FleetPage from "./pages/fleet/FleetPage";
import EmployeePage from "./pages/employee/EmployeePage";
import SettingsPage from "./pages/SettingsPage";
import AuditLogPage from "./pages/AuditLogPage";

function ProtectedLayout() {
  const { isAuthenticated, loading } = useAuth();
  if (loading) {
    return (
      <Center mih="100vh">
        <Loader />
      </Center>
    );
  }
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return (
    <AppLayout>
      <Outlet />
    </AppLayout>
  );
}

export const router = createBrowserRouter([
  { path: "/login", element: <LoginPage /> },
  {
    path: "/",
    element: <ProtectedLayout />,
    children: [
      { index: true, element: <DashboardPage /> },
      { path: "partners", element: <PartnersPage /> },
      { path: "products", element: <ProductsPage /> },
      { path: "units", element: <UnitsPage /> },
      { path: "tax-codes", element: <TaxCodesPage /> },
      { path: "prices", element: <PricingPage /> },
      { path: "users", element: <UsersPage /> },
      { path: "accounting", element: <AccountingPage /> },
      { path: "invoicing", element: <InvoicingPage /> },
      { path: "purchasing", element: <PurchasingPage /> },
      { path: "sales", element: <SalesOrderPage /> },
      { path: "inventory", element: <InventoryPage /> },
      { path: "returns", element: <ReturnsPage /> },
      { path: "reports/custom", element: <CustomReportPage /> },
      { path: "reports/bpom", element: <BpomReportPage /> },
      { path: "tax", element: <TaxPage /> },
      { path: "fleet", element: <FleetPage /> },
      { path: "employee", element: <EmployeePage /> },
      { path: "settings", element: <SettingsPage /> },
      { path: "audit-logs", element: <AuditLogPage /> },
    ],
  },
  { path: "*", element: <Navigate to="/" replace /> },
]);
