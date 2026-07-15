import { useState } from "react";
import {
  Card, Group, Button, Badge, Table, ScrollArea, Modal, Select, TextInput,
  NumberInput, Stack, ActionIcon, Center, Loader, Text, Divider, Tooltip,
} from "@mantine/core";
import { DateInput } from "@mantine/dates";
import { notifications } from "@mantine/notifications";
import { IconPlus, IconTrash, IconCircleCheck, IconTruckReturn } from "@tabler/icons-react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import dayjs from "dayjs";
import { api } from "../../lib/api";
import { formatIDR } from "../../lib/format";

const EP = "/returns/sales-returns/";
const REASONS = [
  { value: "damaged", label: "Rusak" },
  { value: "expired", label: "Kedaluwarsa" },
  { value: "wrong", label: "Salah Kirim" },
  { value: "other", label: "Lainnya" },
];

interface RLine { product: string; batch: string; description: string; quantity: number; unit_price: number; }

export default function SalesReturnTab() {
  const qc = useQueryClient();
  const [open, setOpen] = useState(false);
  const [invoiceId, setInvoiceId] = useState("");
  const [reason, setReason] = useState("damaged");
  const [wh, setWh] = useState("");
  const [dt, setDt] = useState<Date | null>(new Date());
  const [lines, setLines] = useState<RLine[]>([]);

  const { data, isLoading } = useQuery({
    queryKey: [EP],
    queryFn: async () => (await api.get(EP, { params: { page_size: 100, ordering: "-date" } })).data,
  });
  const invoices = useQuery({
    queryKey: ["invoices-for-return"],
    queryFn: async () => (await api.get("/invoicing/sales-invoices/", { params: { page_size: 300, ordering: "-date" } })).data,
  });
  const batchStock = useQuery({
    queryKey: ["batch-stock-all"],
    // all=1 agar batch yang stoknya sudah 0 (barang sudah terjual) tetap bisa dipilih untuk retur.
    queryFn: async () => (await api.get("/inventory/reports/batch-stock/", { params: { all: 1 } })).data,
  });
  const warehouses = useQuery({
    queryKey: ["inventory-warehouses", "options"],
    queryFn: async () => (await api.get("/inventory/warehouses/", { params: { page_size: 1000 } })).data,
  });

  const rows = data?.results ?? [];
  const invList = (invoices.data?.results ?? []).filter((i: any) => i.status === "posted" || i.status === "paid");
  const invOptions = invList.map((i: any) => ({ value: String(i.id), label: `${i.number || "draft"} · ${i.partner_name} · ${formatIDR(i.total)}` }));
  const whOptions = (warehouses.data?.results ?? []).map((w: any) => ({ value: String(w.id), label: w.name }));
  const selectedInvoice = invList.find((i: any) => String(i.id) === invoiceId);

  const batchOptionsFor = (productId: string) =>
    (batchStock.data?.rows ?? [])
      .filter((b: any) => String(b.product_id) === String(productId))
      .map((b: any) => ({ value: String(b.id), label: `${b.batch_number} · sisa ${b.on_hand}${b.expiry_date ? ` · ED ${dayjs(b.expiry_date).format("DD/MM/YY")}` : ""}` }));

  const reload = () => qc.invalidateQueries({ queryKey: [EP] });

  const onPickInvoice = (v: string | null) => {
    setInvoiceId(v ?? "");
    const inv = invList.find((i: any) => String(i.id) === v);
    if (inv) {
      setLines(inv.lines.map((l: any) => ({
        product: String(l.product), batch: "", description: l.description || l.product_name || "",
        quantity: Number(l.quantity), unit_price: Number(l.unit_price),
      })));
    } else setLines([]);
  };

  const openCreate = () => { setInvoiceId(""); setReason("damaged"); setWh(whOptions[0]?.value ?? ""); setDt(new Date()); setLines([]); setOpen(true); };

  const total = lines.reduce((s, l) => s + (Number(l.quantity) || 0) * (Number(l.unit_price) || 0), 0);

  const createMut = useMutation({
    mutationFn: async () =>
      api.post(EP, {
        partner: selectedInvoice.partner, invoice: Number(invoiceId), date: dayjs(dt ?? new Date()).format("YYYY-MM-DD"),
        reason, warehouse: wh ? Number(wh) : null,
        lines: lines.filter((l) => (Number(l.quantity) || 0) > 0).map((l) => ({
          product: Number(l.product), batch: l.batch ? Number(l.batch) : null,
          description: l.description, quantity: Number(l.quantity), unit_price: Number(l.unit_price),
        })),
      }),
    onSuccess: () => { reload(); setOpen(false); notifications.show({ color: "teal", message: "Retur penjualan disimpan (draft)" }); },
    onError: (e: any) => notifications.show({ color: "red", message: e?.response?.data?.detail ?? "Gagal menyimpan" }),
  });

  const actMut = useMutation({
    mutationFn: async ({ id, action }: { id: number; action: string }) => {
      if (action === "delete") return api.delete(`${EP}${id}/`);
      return api.post(`${EP}${id}/${action}/`, {});
    },
    onSuccess: (res: any, v) => {
      reload();
      qc.invalidateQueries({ queryKey: ["/returns/purchase-returns/"] });
      if (v.action === "to-supplier") {
        const created = res?.data?.created ?? [];
        notifications.show({ color: "teal", message: created.length ? `Dibuat ${created.length} retur ke pemasok: ${created.map((c: any) => c.partner).join(", ")}` : "Retur ke pemasok dibuat" });
      } else {
        notifications.show({ color: "teal", message: v.action === "post" ? "Retur diposting — stok masuk & piutang berkurang" : "Dihapus" });
      }
    },
    onError: (e: any) => notifications.show({ color: "red", message: e?.response?.data?.detail ?? "Aksi gagal" }),
  });

  return (
    <Card withBorder padding={0} radius="md">
      <Group justify="space-between" p="md">
        <Text fw={600}>{rows.length} retur penjualan</Text>
        <Button leftSection={<IconPlus size={16} />} onClick={openCreate}>Retur Penjualan</Button>
      </Group>

      {isLoading ? (
        <Center p="xl"><Loader size="sm" /></Center>
      ) : rows.length === 0 ? (
        <Center p="xl"><Text c="dimmed" size="sm">Belum ada retur penjualan.</Text></Center>
      ) : (
        <ScrollArea>
          <Table striped highlightOnHover verticalSpacing="sm" miw={760}>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Nomor</Table.Th><Table.Th>Tanggal</Table.Th><Table.Th>Pelanggan</Table.Th>
                <Table.Th>Faktur Asal</Table.Th><Table.Th>Alasan</Table.Th>
                <Table.Th style={{ textAlign: "right" }}>Total</Table.Th><Table.Th>Status</Table.Th>
                <Table.Th style={{ textAlign: "right" }}>Aksi</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {rows.map((d: any) => (
                <Table.Tr key={d.id}>
                  <Table.Td><Text ff="monospace">{d.number || "—"}</Text></Table.Td>
                  <Table.Td>{dayjs(d.date).format("DD/MM/YYYY")}</Table.Td>
                  <Table.Td>{d.partner_name}</Table.Td>
                  <Table.Td>{d.invoice_number || "—"}</Table.Td>
                  <Table.Td>{REASONS.find((r) => r.value === d.reason)?.label ?? d.reason}</Table.Td>
                  <Table.Td style={{ textAlign: "right" }}>{formatIDR(d.total)}</Table.Td>
                  <Table.Td><Badge variant="dot" color={d.status === "posted" ? "teal" : "yellow"}>{d.status === "posted" ? "Terposting" : "Draft"}</Badge></Table.Td>
                  <Table.Td>
                    <Group gap={4} justify="flex-end">
                      {d.status === "draft" && (
                        <>
                          <Tooltip label="Posting"><ActionIcon variant="subtle" color="teal" onClick={() => actMut.mutate({ id: d.id, action: "post" })}><IconCircleCheck size={16} /></ActionIcon></Tooltip>
                          <Tooltip label="Hapus"><ActionIcon variant="subtle" color="red" onClick={() => actMut.mutate({ id: d.id, action: "delete" })}><IconTrash size={16} /></ActionIcon></Tooltip>
                        </>
                      )}
                      {d.status === "posted" && (
                        <Tooltip label="Buat retur ke pemasok (per batch)"><ActionIcon variant="subtle" color="orange" disabled={actMut.isPending} loading={actMut.isPending} onClick={() => actMut.mutate({ id: d.id, action: "to-supplier" })}><IconTruckReturn size={16} /></ActionIcon></Tooltip>
                      )}
                    </Group>
                  </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </ScrollArea>
      )}

      <Modal opened={open} onClose={() => setOpen(false)} title="Retur Penjualan Baru" size="xl" centered>
        <Stack>
          <Group grow>
            <Select label="Faktur asal (bukti pembelian)" placeholder="Pilih faktur" searchable data={invOptions} value={invoiceId || null} onChange={onPickInvoice} />
            <Select label="Alasan" data={REASONS} value={reason} onChange={(v) => setReason(v ?? "damaged")} />
          </Group>
          <Group grow>
            <Select label="Gudang penerima" data={whOptions} value={wh} onChange={(v) => setWh(v ?? "")} searchable />
            <DateInput label="Tanggal" valueFormat="DD/MM/YYYY" value={dt} onChange={setDt} />
          </Group>

          <Divider label="Barang yang diretur" labelPosition="left" />
          {lines.length === 0 ? (
            <Text c="dimmed" size="sm">Pilih faktur untuk memuat baris barang.</Text>
          ) : (
            <ScrollArea>
              <Table miw={640} verticalSpacing="xs">
                <Table.Thead>
                  <Table.Tr>
                    <Table.Th>Barang</Table.Th><Table.Th style={{ width: 220 }}>Batch (asal pemasok)</Table.Th>
                    <Table.Th style={{ width: 80 }}>Qty</Table.Th><Table.Th style={{ width: 120 }}>Harga</Table.Th>
                  </Table.Tr>
                </Table.Thead>
                <Table.Tbody>
                  {lines.map((l, i) => (
                    <Table.Tr key={i}>
                      <Table.Td><TextInput value={l.description} onChange={(e) => { const n = [...lines]; n[i].description = e.currentTarget.value; setLines(n); }} /></Table.Td>
                      <Table.Td>
                        <Select placeholder="pilih batch" searchable clearable data={batchOptionsFor(l.product)}
                          value={l.batch || null} onChange={(v) => { const n = [...lines]; n[i].batch = v ?? ""; setLines(n); }} />
                      </Table.Td>
                      <Table.Td><NumberInput min={0} hideControls value={l.quantity} onChange={(v) => { const n = [...lines]; n[i].quantity = Number(v) || 0; setLines(n); }} /></Table.Td>
                      <Table.Td><NumberInput min={0} thousandSeparator="." decimalSeparator="," hideControls value={l.unit_price} onChange={(v) => { const n = [...lines]; n[i].unit_price = Number(v) || 0; setLines(n); }} /></Table.Td>
                    </Table.Tr>
                  ))}
                </Table.Tbody>
              </Table>
            </ScrollArea>
          )}
          <Group justify="flex-end"><Text size="sm">Total retur: <b>{formatIDR(total)}</b></Text></Group>
          <Button disabled={!invoiceId || total <= 0} loading={createMut.isPending} onClick={() => createMut.mutate()}>Simpan Draft</Button>
        </Stack>
      </Modal>
    </Card>
  );
}
