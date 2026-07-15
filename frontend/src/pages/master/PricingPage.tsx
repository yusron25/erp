import { Tabs, Badge } from "@mantine/core";
import { IconStairs, IconUserDollar } from "@tabler/icons-react";
import { useQuery } from "@tanstack/react-query";
import { PageHeader } from "../../components/PageHeader";
import { CrudTable, type Column, type FormField } from "../../components/CrudTable";
import { api } from "../../lib/api";
import { formatIDR } from "../../lib/format";

function useProductOptions() {
  const q = useQuery({
    queryKey: ["products", "options"],
    queryFn: async () => (await api.get("/products/", { params: { page_size: 1000 } })).data,
  });
  return (q.data?.results ?? []).map((p: any) => ({ value: String(p.id), label: `${p.code || ""} ${p.name}`.trim() }));
}

function useCustomerOptions() {
  const q = useQuery({
    queryKey: ["partners", "customers"],
    queryFn: async () => (await api.get("/partners/", { params: { page_size: 1000 } })).data,
  });
  return (q.data?.results ?? [])
    .filter((p: any) => p.kind === "customer" || p.kind === "both")
    .map((p: any) => ({ value: String(p.id), label: p.name }));
}

function LevelPrices() {
  const products = useProductOptions();
  const columns: Column[] = [
    { key: "product_name", label: "Produk" },
    { key: "level", label: "Level", render: (r) => <Badge variant="light">Level {r.level}</Badge> },
    { key: "price", label: "Harga", align: "right", render: (r) => formatIDR(r.price) },
  ];
  const fields: FormField[] = [
    { name: "product", label: "Produk", type: "select", required: true, options: products, span: 12 },
    { name: "level", label: "Level", type: "select", required: true, options: [1, 2, 3, 4, 5].map((i) => ({ value: String(i), label: `Level ${i}` })) },
    { name: "price", label: "Harga (Rp)", type: "number", required: true, thousand: true },
  ];
  return (
    <CrudTable
      title="Harga Level"
      endpoint="/product-prices/"
      columns={columns}
      fields={fields}
      defaultValues={{ product: "", level: "1", price: 0 }}
      searchPlaceholder="Cari produk…"
    />
  );
}

function SpecialPrices() {
  const products = useProductOptions();
  const customers = useCustomerOptions();
  const columns: Column[] = [
    { key: "partner_name", label: "Pelanggan" },
    { key: "product_name", label: "Produk" },
    { key: "price", label: "Harga Khusus", align: "right", render: (r) => formatIDR(r.price) },
  ];
  const fields: FormField[] = [
    { name: "partner", label: "Pelanggan", type: "select", required: true, options: customers, span: 12 },
    { name: "product", label: "Produk", type: "select", required: true, options: products, span: 12 },
    { name: "price", label: "Harga Khusus (Rp)", type: "number", required: true, thousand: true, span: 12 },
  ];
  return (
    <CrudTable
      title="Harga Khusus Pelanggan"
      endpoint="/customer-prices/"
      columns={columns}
      fields={fields}
      defaultValues={{ partner: "", product: "", price: 0 }}
      searchPlaceholder="Cari pelanggan / produk…"
    />
  );
}

export default function PricingPage() {
  return (
    <>
      <PageHeader title="Daftar Harga" subtitle="Harga jual bertingkat per level & harga khusus pelanggan" />
      <Tabs defaultValue="level" keepMounted={false}>
        <Tabs.List mb="lg">
          <Tabs.Tab value="level" leftSection={<IconStairs size={16} />}>Harga per Level</Tabs.Tab>
          <Tabs.Tab value="khusus" leftSection={<IconUserDollar size={16} />}>Harga Khusus Pelanggan</Tabs.Tab>
        </Tabs.List>
        <Tabs.Panel value="level"><LevelPrices /></Tabs.Panel>
        <Tabs.Panel value="khusus"><SpecialPrices /></Tabs.Panel>
      </Tabs>
    </>
  );
}
