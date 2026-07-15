import {
  IconLayoutDashboard,
  IconUsers,
  IconBox,
  IconRuler,
  IconReceipt2,
  IconUser,
  IconBook,
  IconFileInvoice,
  IconShoppingCart,
  IconReceipt,
  IconCar,
  IconUsersGroup,
  IconSettings,
  IconHistory,
  IconShoppingBag,
  IconBuildingWarehouse,
  IconReportAnalytics,
  IconTags,
  IconArrowBackUp,
  IconVaccine,
  type Icon,
} from "@tabler/icons-react";

export interface NavItem {
  label: string;
  path: string;
  icon: Icon;
  roles?: string[]; // bila diisi, item hanya tampil untuk peran ini
}

export interface NavGroup {
  label: string | null;
  items: NavItem[];
}

export const navGroups: NavGroup[] = [
  {
    label: null,
    items: [{ label: "Dashboard", path: "/", icon: IconLayoutDashboard }],
  },
  {
    label: "Master Data",
    items: [
      { label: "Mitra", path: "/partners", icon: IconUsers },
      { label: "Produk", path: "/products", icon: IconBox },
      { label: "Satuan", path: "/units", icon: IconRuler },
      { label: "Kode Pajak", path: "/tax-codes", icon: IconReceipt2 },
      { label: "Daftar Harga", path: "/prices", icon: IconTags },
      { label: "Pengguna", path: "/users", icon: IconUser, roles: ["admin"] },
    ],
  },
  {
    label: "Modul",
    items: [
      { label: "Accounting", path: "/accounting", icon: IconBook },
      { label: "Sales", path: "/sales", icon: IconShoppingBag },
      { label: "Invoicing", path: "/invoicing", icon: IconFileInvoice },
      { label: "Purchasing", path: "/purchasing", icon: IconShoppingCart },
      { label: "Inventaris", path: "/inventory", icon: IconBuildingWarehouse },
      { label: "Retur Barang", path: "/returns", icon: IconArrowBackUp },
      { label: "Tax", path: "/tax", icon: IconReceipt },
      { label: "Fleet", path: "/fleet", icon: IconCar },
      { label: "Employee", path: "/employee", icon: IconUsersGroup },
      { label: "Laporan Kustom", path: "/reports/custom", icon: IconReportAnalytics },
      { label: "Laporan BPOM", path: "/reports/bpom", icon: IconVaccine },
    ],
  },
  {
    label: null,
    items: [
      { label: "Log Audit", path: "/audit-logs", icon: IconHistory, roles: ["admin", "accountant"] },
      { label: "Pengaturan", path: "/settings", icon: IconSettings },
    ],
  },
];
