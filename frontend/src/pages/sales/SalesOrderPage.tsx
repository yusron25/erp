import { useState } from "react";
import {
  Card,
  Table,
  Group,
  Button,
  Badge,
  ScrollArea,
  Modal,
  Select,
  NumberInput,
  TextInput,
  Stack,
  ActionIcon,
  Center,
  Loader,
  Text,
  Divider,
  Tooltip,
} from "@mantine/core";
import { DateInput } from "@mantine/dates";
import { useForm } from "@mantine/form";
import { notifications } from "@mantine/notifications";
import { IconPlus, IconTrash, IconCircleCheck, IconFileInvoice } from "@tabler/icons-react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import dayjs from "dayjs";
import { PageHeader } from "../../components/PageHeader";
import { api } from "../../lib/api";
import { formatIDR } from "../../lib/format";

const ENDPOINT = "/sales/sales-orders/";
const STATUS: Record<string, { label: string; color: string }> = {
  draft: { label: "Draft / Penawaran", color: "yellow" },
  confirmed: { label: "Dikonfirmasi", color: "blue" },
  invoiced: { label: "Difakturkan", color: "teal" },
  cancelled: { label: "Batal", color: "gray" },
};

interface Line {
  product: string;
  batch: string;
  description: string;
  quantity: number;
  unit_price: number;
  tax_code: string;
}
const emptyLine = (): Line => ({ product: "", batch: "", description: "", quantity: 1, unit_price: 0, tax_code: "" });

function SalesOrderModal({ opened, onClose }: { opened: boolean; onClose: () => void }) {
  const qc = useQueryClient();
  const { data: partners = [] } = useQuery({ queryKey: ["partners-all"], queryFn: async () => (await api.get("/partners/", { params: { page_size: 1000 } })).data.results });
  const { data: credit } = useQuery({ queryKey: ["customer-credit"], queryFn: async () => (await api.get("/invoicing/reports/customer-credit/")).data });
  const { data: products = [] } = useQuery({ queryKey: ["products-all"], queryFn: async () => (await api.get("/products/", { params: { page_size: 1000 } })).data.results });
  const { data: taxCodes = [] } = useQuery({ queryKey: ["tax-codes-all"], queryFn: async () => (await api.get("/tax-codes/", { params: { page_size: 100 } })).data.results });
  const { data: priceBook } = useQuery({ queryKey: ["price-book"], queryFn: async () => (await api.get("/price-book/")).data.book as Record<string, Record<string, string>> });
  const { data: specialPrices = [] } = useQuery({ queryKey: ["customer-prices-all"], queryFn: async () => (await api.get("/customer-prices/", { params: { page_size: 1000 } })).data.results });
  const { data: batchStock } = useQuery({ queryKey: ["batch-stock-all"], queryFn: async () => (await api.get("/inventory/reports/batch-stock/", { params: { all: 1 } })).data });

  const batchesFor = (productId: string) =>
    (batchStock?.rows ?? [])
      .filter((b: any) => String(b.product_id) === String(productId))
      .sort((a: any, z: any) => String(a.expiry_date || "9999").localeCompare(String(z.expiry_date || "9999")));
  const batchOptionsFor = (productId: string) =>
    batchesFor(productId).filter((b: any) => Number(b.on_hand) > 0)
      .map((b: any) => ({ value: String(b.id), label: `${b.batch_number} · sisa ${b.on_hand}${b.expiry_date ? ` · ED ${dayjs(b.expiry_date).format("DD/MM/YY")}` : ""}` }));

  // Harga bertingkat: harga khusus pelanggan → harga level pelanggan → harga default produk.
  const resolvePrice = (partnerId: string, productId: string): number | null => {
    if (!partnerId || !productId) return null;
    const special = specialPrices.find((s: any) => String(s.partner) === partnerId && String(s.product) === productId);
    if (special) return Number(special.price);
    const partner = partners.find((p: any) => String(p.id) === partnerId);
    const lvl = Number(partner?.price_level);
    const tier = priceBook?.[productId]?.[String(lvl >= 1 && lvl <= 5 ? lvl : 1)];
    return tier !== undefined ? Number(tier) : null;
  };

  const creditMap: Record<string, { ok: boolean; note?: string }> = {};
  (credit?.rows ?? []).forEach((r: any) => { creditMap[String(r.id)] = { ok: r.ok, note: r.note }; });
  const partnerOptions = partners.filter((p: any) => ["customer", "both"].includes(p.kind)).map((p: any) => {
    const e = creditMap[String(p.id)];
    const blocked = e && !e.ok;
    return { value: String(p.id), label: blocked ? `⛔ ${p.name} — ${(e.note || "diblokir").slice(0, 55)}` : p.name, disabled: !!blocked };
  });
  const productOptions = products.map((p: any) => ({ value: String(p.id), label: `${p.code || ""} ${p.name}`.trim() }));
  const taxOptions = taxCodes.filter((t: any) => t.nature === "output").map((t: any) => ({ value: String(t.id), label: `${t.code} (${t.rate}%)` }));
  const taxRate = (id: string) => Number(taxCodes.find((t: any) => String(t.id) === id)?.rate ?? 0);

  const form = useForm<{ partner: string; date: Date | null; lines: Line[] }>({
    initialValues: { partner: "", date: new Date(), lines: [emptyLine(), emptyLine()] },
  });
  const lines = form.values.lines;
  const subtotal = lines.reduce((s, l) => s + (Number(l.quantity) || 0) * (Number(l.unit_price) || 0), 0);
  const taxTotal = lines.reduce((s, l) => s + ((Number(l.quantity) || 0) * (Number(l.unit_price) || 0) * (l.tax_code ? taxRate(l.tax_code) : 0)) / 100, 0);
  const total = subtotal + taxTotal;
  const valid = form.values.partner && lines.some((l) => (Number(l.quantity) || 0) * (Number(l.unit_price) || 0) > 0);

  const onProductChange = (i: number, value: string | null) => {
    form.setFieldValue(`lines.${i}.product`, value ?? "");
    const prod = products.find((p: any) => String(p.id) === value);
    if (prod) {
      const leveled = resolvePrice(form.values.partner, value ?? "");
      form.setFieldValue(`lines.${i}.unit_price`, leveled ?? (Number(prod.sale_price) || 0));
      if (prod.sale_tax) form.setFieldValue(`lines.${i}.tax_code`, String(prod.sale_tax));
      if (!form.values.lines[i].description) form.setFieldValue(`lines.${i}.description`, prod.name);
      const opts = batchesFor(value ?? "").filter((b: any) => Number(b.on_hand) > 0);
      form.setFieldValue(`lines.${i}.batch`, opts[0] ? String(opts[0].id) : "");
    } else {
      form.setFieldValue(`lines.${i}.batch`, "");
    }
  };

  const onPartnerChange = (value: string | null) => {
    form.setFieldValue("partner", value ?? "");
    if (!value) return;
    form.values.lines.forEach((ln, i) => {
      if (!ln.product) return;
      const leveled = resolvePrice(value, ln.product);
      if (leveled !== null) form.setFieldValue(`lines.${i}.unit_price`, leveled);
    });
  };

  const createMut = useMutation({
    mutationFn: async () =>
      api.post(ENDPOINT, {
        partner: Number(form.values.partner),
        date: dayjs(form.values.date ?? new Date()).format("YYYY-MM-DD"),
        lines: lines.filter((l) => (Number(l.quantity) || 0) * (Number(l.unit_price) || 0) > 0).map((l) => ({
          product: l.product ? Number(l.product) : null,
          batch: l.batch ? Number(l.batch) : null,
          description: l.description,
          quantity: Number(l.quantity) || 0,
          unit_price: Number(l.unit_price) || 0,
          tax_code: l.tax_code ? Number(l.tax_code) : null,
        })),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: [ENDPOINT] });
      notifications.show({ color: "teal", message: "Sales order disimpan (draft)" });
      onClose();
    },
    onError: (e: any) => notifications.show({ color: "red", message: e?.response?.data?.detail ?? "Gagal menyimpan" }),
  });

  return (
    <Modal opened={opened} onClose={onClose} title="Sales Order Baru" size="xl" centered>
      <Stack>
        <Group grow>
          <Select label="Pelanggan" placeholder="Pilih pelanggan" searchable data={partnerOptions} value={form.values.partner || null} onChange={onPartnerChange} error={form.errors.partner} />
          <DateInput label="Tanggal" valueFormat="DD/MM/YYYY" {...form.getInputProps("date")} />
        </Group>
        <Divider label="Baris" labelPosition="left" />
        <ScrollArea>
          <Table miw={620} verticalSpacing="xs">
            <Table.Thead>
              <Table.Tr>
                <Table.Th style={{ width: "22%" }}>Produk</Table.Th>
                <Table.Th style={{ width: 180 }}>Batch / ED</Table.Th>
                <Table.Th>Keterangan</Table.Th>
                <Table.Th style={{ width: 70 }}>Qty</Table.Th>
                <Table.Th style={{ width: 120 }}>Harga</Table.Th>
                <Table.Th style={{ width: 110 }}>Pajak</Table.Th>
                <Table.Th />
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {lines.map((_, i) => (
                <Table.Tr key={i}>
                  <Table.Td><Select placeholder="—" searchable clearable data={productOptions} value={form.values.lines[i].product || null} onChange={(v) => onProductChange(i, v)} /></Table.Td>
                  <Table.Td><Select placeholder="batch" searchable clearable data={batchOptionsFor(form.values.lines[i].product)} value={form.values.lines[i].batch || null} onChange={(v) => form.setFieldValue(`lines.${i}.batch`, v ?? "")} /></Table.Td>
                  <Table.Td><TextInput placeholder="Keterangan" {...form.getInputProps(`lines.${i}.description`)} /></Table.Td>
                  <Table.Td><NumberInput min={0} hideControls {...form.getInputProps(`lines.${i}.quantity`)} /></Table.Td>
                  <Table.Td><NumberInput min={0} thousandSeparator="." decimalSeparator="," hideControls {...form.getInputProps(`lines.${i}.unit_price`)} /></Table.Td>
                  <Table.Td><Select placeholder="—" clearable data={taxOptions} {...form.getInputProps(`lines.${i}.tax_code`)} /></Table.Td>
                  <Table.Td><ActionIcon color="red" variant="subtle" disabled={lines.length <= 1} onClick={() => form.removeListItem("lines", i)}><IconTrash size={16} /></ActionIcon></Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </ScrollArea>
        <Group justify="space-between">
          <Button variant="light" size="xs" leftSection={<IconPlus size={14} />} onClick={() => form.insertListItem("lines", emptyLine())}>Tambah baris</Button>
          <Group gap="lg">
            <Text size="sm">Subtotal: <b>{formatIDR(subtotal)}</b></Text>
            <Text size="sm">PPN: <b>{formatIDR(taxTotal)}</b></Text>
            <Text size="sm">Total: <b>{formatIDR(total)}</b></Text>
          </Group>
        </Group>
        <Button mt="sm" disabled={!valid} loading={createMut.isPending} onClick={() => createMut.mutate()}>Simpan Draft</Button>
      </Stack>
    </Modal>
  );
}

export default function SalesOrderPage() {
  const qc = useQueryClient();
  const [opened, setOpened] = useState(false);
  const { data, isLoading } = useQuery({
    queryKey: [ENDPOINT],
    queryFn: async () => (await api.get(ENDPOINT, { params: { page_size: 100, ordering: "-date" } })).data,
  });
  const orders = data?.results ?? [];

  const actionMut = useMutation({
    mutationFn: async ({ id, action }: { id: number; action: "confirm" | "make-invoice" | "delete" }) => {
      if (action === "delete") return api.delete(`${ENDPOINT}${id}/`);
      return api.post(`${ENDPOINT}${id}/${action}/`);
    },
    onSuccess: (res: any, v) => {
      qc.invalidateQueries({ queryKey: [ENDPOINT] });
      if (v.action === "make-invoice") {
        qc.invalidateQueries({ queryKey: ["/invoicing/sales-invoices/"] });
        notifications.show({ color: "teal", title: "Faktur dibuat (draft)", message: "Buka menu Invoicing untuk memposting faktur." });
      } else {
        notifications.show({ color: "teal", message: v.action === "confirm" ? "Sales order dikonfirmasi" : "Dihapus" });
      }
    },
    onError: (e: any) => notifications.show({ color: "red", message: e?.response?.data?.detail ?? "Aksi gagal" }),
  });

  return (
    <>
      <PageHeader title="Sales" subtitle="Sales Order / Penawaran → jadikan Faktur Penjualan" />
      <Card withBorder padding={0} radius="md">
        <Group justify="space-between" p="md">
          <Text fw={600}>{orders.length} sales order</Text>
          <Button leftSection={<IconPlus size={16} />} onClick={() => setOpened(true)}>Tambah Sales Order</Button>
        </Group>

        {isLoading ? (
          <Center p="xl"><Loader size="sm" /></Center>
        ) : orders.length === 0 ? (
          <Center p="xl"><Text c="dimmed" size="sm">Belum ada sales order.</Text></Center>
        ) : (
          <ScrollArea>
            <Table striped highlightOnHover verticalSpacing="sm" miw={720}>
              <Table.Thead>
                <Table.Tr>
                  <Table.Th>Nomor</Table.Th>
                  <Table.Th>Tanggal</Table.Th>
                  <Table.Th>Pelanggan</Table.Th>
                  <Table.Th style={{ textAlign: "right" }}>Total</Table.Th>
                  <Table.Th>Status</Table.Th>
                  <Table.Th style={{ textAlign: "right" }}>Aksi</Table.Th>
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {orders.map((o: any) => (
                  <Table.Tr key={o.id}>
                    <Table.Td><Text ff="monospace">{o.number || "—"}</Text></Table.Td>
                    <Table.Td>{dayjs(o.date).format("DD/MM/YYYY")}</Table.Td>
                    <Table.Td>{o.partner_name}</Table.Td>
                    <Table.Td style={{ textAlign: "right" }}>{formatIDR(o.total)}</Table.Td>
                    <Table.Td>
                      <Badge variant="dot" color={STATUS[o.status]?.color}>{STATUS[o.status]?.label ?? o.status}</Badge>
                      {o.invoice_number && <Text size="xs" c="dimmed">{o.invoice_number}</Text>}
                    </Table.Td>
                    <Table.Td>
                      <Group gap={4} justify="flex-end">
                        {o.status === "draft" && (
                          <>
                            <Tooltip label="Konfirmasi"><ActionIcon variant="subtle" color="blue" onClick={() => actionMut.mutate({ id: o.id, action: "confirm" })}><IconCircleCheck size={16} /></ActionIcon></Tooltip>
                            <Tooltip label="Hapus"><ActionIcon variant="subtle" color="red" onClick={() => actionMut.mutate({ id: o.id, action: "delete" })}><IconTrash size={16} /></ActionIcon></Tooltip>
                          </>
                        )}
                        {o.status === "confirmed" && (
                          <Tooltip label="Jadikan Faktur"><ActionIcon variant="subtle" color="teal" onClick={() => actionMut.mutate({ id: o.id, action: "make-invoice" })}><IconFileInvoice size={16} /></ActionIcon></Tooltip>
                        )}
                      </Group>
                    </Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
            </Table>
          </ScrollArea>
        )}
        {opened && <SalesOrderModal opened={opened} onClose={() => setOpened(false)} />}
      </Card>
    </>
  );
}
