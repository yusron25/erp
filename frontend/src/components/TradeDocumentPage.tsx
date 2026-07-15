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
import {
  IconPlus,
  IconTrash,
  IconCircleCheck,
  IconCash,
  IconPrinter,
} from "@tabler/icons-react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import dayjs from "dayjs";
import { api } from "../lib/api";
import { openPdf } from "../lib/pdf";
import { formatIDR } from "../lib/format";

interface Props {
  endpoint: string;
  docNoun: string;
  partnerKinds: string[];
  partnerLabel: string;
  taxNature: "output" | "input";
  priceField: "sale_price" | "purchase_price";
  taxField: "sale_tax" | "purchase_tax";
  pdfAction?: boolean;
  eligibilityUrl?: string; // endpoint {rows:[{id, ok, note}]} untuk nonaktifkan mitra tak memenuhi syarat
  customerPricing?: boolean; // aktifkan harga bertingkat per level pelanggan + harga khusus
  batchSelect?: boolean; // aktifkan pilih batch per baris (untuk penyaluran OOT/BPOM)
}

const STATUS: Record<string, { label: string; color: string }> = {
  draft: { label: "Draft", color: "yellow" },
  posted: { label: "Terposting", color: "teal" },
  paid: { label: "Lunas", color: "blue" },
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

function emptyLine(): Line {
  return { product: "", batch: "", description: "", quantity: 1, unit_price: 0, tax_code: "" };
}

export function TradeDocumentPage({
  endpoint,
  docNoun,
  partnerKinds,
  partnerLabel,
  taxNature,
  priceField,
  taxField,
  pdfAction,
  eligibilityUrl,
  customerPricing,
  batchSelect,
}: Props) {
  const qc = useQueryClient();
  const [opened, setOpened] = useState(false);
  const [payTarget, setPayTarget] = useState<any | null>(null);
  const [payMethod, setPayMethod] = useState("Transfer Bank");

  const { data, isLoading } = useQuery({
    queryKey: [endpoint],
    queryFn: async () => (await api.get(endpoint, { params: { page_size: 100, ordering: "-date" } })).data,
  });
  const { data: partners = [] } = useQuery({
    queryKey: ["partners-all"],
    queryFn: async () => (await api.get("/partners/", { params: { page_size: 1000 } })).data.results,
  });
  const { data: products = [] } = useQuery({
    queryKey: ["products-all"],
    queryFn: async () => (await api.get("/products/", { params: { page_size: 1000 } })).data.results,
  });
  const { data: taxCodes = [] } = useQuery({
    queryKey: ["tax-codes-all"],
    queryFn: async () => (await api.get("/tax-codes/", { params: { page_size: 100 } })).data.results,
  });
  const { data: eligibility } = useQuery({
    queryKey: ["eligibility", eligibilityUrl],
    queryFn: async () => (await api.get(eligibilityUrl!)).data,
    enabled: !!eligibilityUrl,
  });
  const { data: priceBook } = useQuery({
    queryKey: ["price-book"],
    queryFn: async () => (await api.get("/price-book/")).data.book as Record<string, Record<string, string>>,
    enabled: !!customerPricing,
  });
  const { data: specialPrices = [] } = useQuery({
    queryKey: ["customer-prices-all"],
    queryFn: async () => (await api.get("/customer-prices/", { params: { page_size: 1000 } })).data.results,
    enabled: !!customerPricing,
  });
  const { data: batchStock } = useQuery({
    queryKey: ["batch-stock-all"],
    queryFn: async () => (await api.get("/inventory/reports/batch-stock/", { params: { all: 1 } })).data,
    enabled: !!batchSelect,
  });

  // Batch tersedia untuk sebuah produk (urut ED terdekat dulu = FEFO).
  const batchesFor = (productId: string) =>
    (batchStock?.rows ?? [])
      .filter((b: any) => String(b.product_id) === String(productId))
      .sort((a: any, z: any) => String(a.expiry_date || "9999").localeCompare(String(z.expiry_date || "9999")));
  const batchOptionsFor = (productId: string) =>
    batchesFor(productId)
      .filter((b: any) => Number(b.on_hand) > 0)
      .map((b: any) => ({
        value: String(b.id),
        label: `${b.batch_number} · sisa ${b.on_hand}${b.expiry_date ? ` · ED ${dayjs(b.expiry_date).format("DD/MM/YY")}` : ""}`,
      }));

  // Resolusi harga bertingkat: harga khusus pelanggan → harga level pelanggan → harga default produk.
  const resolvePrice = (partnerId: string, productId: string): number | null => {
    if (!customerPricing || !partnerId || !productId) return null;
    const special = specialPrices.find(
      (s: any) => String(s.partner) === partnerId && String(s.product) === productId,
    );
    if (special) return Number(special.price);
    const partner = partners.find((p: any) => String(p.id) === partnerId);
    const lvl = Number(partner?.price_level);
    const level = String(lvl >= 1 && lvl <= 5 ? lvl : 1);
    const tier = priceBook?.[productId]?.[level];
    if (tier !== undefined) return Number(tier);
    return null;
  };

  const eligMap: Record<string, { ok: boolean; note?: string }> = {};
  (eligibility?.rows ?? []).forEach((r: any) => { eligMap[String(r.id)] = { ok: r.ok, note: r.note }; });

  const docs = data?.results ?? [];
  const partnerOptions = partners
    .filter((p: any) => partnerKinds.includes(p.kind))
    .map((p: any) => {
      const e = eligMap[String(p.id)];
      const blocked = e && !e.ok;
      return {
        value: String(p.id),
        label: blocked ? `⛔ ${p.name} — ${(e.note || "tidak memenuhi syarat").slice(0, 60)}` : p.name,
        disabled: !!blocked,
      };
    });
  const productOptions = products.map((p: any) => ({ value: String(p.id), label: `${p.code || ""} ${p.name}`.trim() }));
  const taxOptions = taxCodes
    .filter((t: any) => t.nature === taxNature)
    .map((t: any) => ({ value: String(t.id), label: `${t.code} (${t.rate}%)` }));
  const taxRate = (id: string) => Number(taxCodes.find((t: any) => String(t.id) === id)?.rate ?? 0);

  const form = useForm<{ partner: string; date: Date | null; due_date: Date | null; lines: Line[] }>({
    initialValues: { partner: "", date: new Date(), due_date: null, lines: [emptyLine(), emptyLine()] },
  });
  const lines = form.values.lines;
  const subtotal = lines.reduce((s, l) => s + (Number(l.quantity) || 0) * (Number(l.unit_price) || 0), 0);
  const taxTotal = lines.reduce(
    (s, l) => s + ((Number(l.quantity) || 0) * (Number(l.unit_price) || 0) * (l.tax_code ? taxRate(l.tax_code) : 0)) / 100,
    0,
  );
  const total = subtotal + taxTotal;
  const valid = form.values.partner && lines.some((l) => (Number(l.quantity) || 0) * (Number(l.unit_price) || 0) > 0);

  const openCreate = () => {
    form.setValues({ partner: "", date: new Date(), due_date: null, lines: [emptyLine(), emptyLine()] });
    setOpened(true);
  };

  const onProductChange = (i: number, value: string | null) => {
    form.setFieldValue(`lines.${i}.product`, value ?? "");
    const prod = products.find((p: any) => String(p.id) === value);
    if (prod) {
      const leveled = resolvePrice(form.values.partner, value ?? "");
      form.setFieldValue(`lines.${i}.unit_price`, leveled ?? (Number(prod[priceField]) || 0));
      if (prod[taxField]) form.setFieldValue(`lines.${i}.tax_code`, String(prod[taxField]));
      if (!form.values.lines[i].description) form.setFieldValue(`lines.${i}.description`, prod.name);
      if (batchSelect) {
        // Auto-pilih batch FEFO (ED terdekat) yang masih ada stok; bisa diganti manual.
        const opts = batchesFor(value ?? "").filter((b: any) => Number(b.on_hand) > 0);
        form.setFieldValue(`lines.${i}.batch`, opts[0] ? String(opts[0].id) : "");
      }
    } else {
      // Produk dikosongkan → bersihkan batch agar tak tertinggal referensi menggantung.
      form.setFieldValue(`lines.${i}.batch`, "");
    }
  };

  // Saat pelanggan berganti, hitung ulang harga tiap baris menurut level pelanggan baru.
  const onPartnerChange = (value: string | null) => {
    form.setFieldValue("partner", value ?? "");
    if (!customerPricing || !value) return;
    form.values.lines.forEach((ln, i) => {
      if (!ln.product) return;
      const leveled = resolvePrice(value, ln.product);
      if (leveled !== null) form.setFieldValue(`lines.${i}.unit_price`, leveled);
    });
  };

  const createMut = useMutation({
    mutationFn: async () =>
      api.post(endpoint, {
        partner: Number(form.values.partner),
        date: dayjs(form.values.date ?? new Date()).format("YYYY-MM-DD"),
        due_date: form.values.due_date ? dayjs(form.values.due_date).format("YYYY-MM-DD") : null,
        lines: lines
          .filter((l) => (Number(l.quantity) || 0) * (Number(l.unit_price) || 0) > 0)
          .map((l) => ({
            product: l.product ? Number(l.product) : null,
            batch: batchSelect && l.product && l.batch ? Number(l.batch) : null,
            description: l.description,
            quantity: Number(l.quantity) || 0,
            unit_price: Number(l.unit_price) || 0,
            tax_code: l.tax_code ? Number(l.tax_code) : null,
          })),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: [endpoint] });
      notifications.show({ color: "teal", message: `${docNoun} disimpan sebagai draft` });
      setOpened(false);
    },
    onError: (e: any) => notifications.show({ color: "red", message: e?.response?.data?.detail ?? "Gagal menyimpan" }),
  });

  const actionMut = useMutation({
    mutationFn: async ({ id, action, body }: { id: number; action: string; body?: any }) => {
      if (action === "delete") return api.delete(`${endpoint}${id}/`);
      return api.post(`${endpoint}${id}/${action}/`, body ?? {});
    },
    onSuccess: (_d, v) => {
      qc.invalidateQueries({ queryKey: [endpoint] });
      qc.invalidateQueries({ queryKey: ["report"] });
      qc.invalidateQueries({ queryKey: ["aging"] });
      setPayTarget(null);
      notifications.show({
        color: "teal",
        message: v.action === "post" ? `${docNoun} diposting` : v.action === "pay" ? "Pembayaran dicatat" : "Dihapus",
      });
    },
    onError: (e: any) => notifications.show({ color: "red", message: e?.response?.data?.detail ?? "Aksi gagal" }),
  });

  return (
    <Card withBorder padding={0} radius="md">
      <Group justify="space-between" p="md">
        <Text fw={600}>{docs.length} {docNoun.toLowerCase()}</Text>
        <Button leftSection={<IconPlus size={16} />} onClick={openCreate}>Tambah {docNoun}</Button>
      </Group>

      {isLoading ? (
        <Center p="xl"><Loader size="sm" /></Center>
      ) : docs.length === 0 ? (
        <Center p="xl"><Text c="dimmed" size="sm">Belum ada {docNoun.toLowerCase()}.</Text></Center>
      ) : (
        <ScrollArea>
          <Table striped highlightOnHover verticalSpacing="sm" miw={720}>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Nomor</Table.Th>
                <Table.Th>Tanggal</Table.Th>
                <Table.Th>{partnerLabel}</Table.Th>
                <Table.Th style={{ textAlign: "right" }}>Total</Table.Th>
                <Table.Th>Status</Table.Th>
                <Table.Th style={{ textAlign: "right" }}>Aksi</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {docs.map((d: any) => (
                <Table.Tr key={d.id}>
                  <Table.Td><Text ff="monospace">{d.number || "—"}</Text></Table.Td>
                  <Table.Td>{dayjs(d.date).format("DD/MM/YYYY")}</Table.Td>
                  <Table.Td>{d.partner_name}</Table.Td>
                  <Table.Td style={{ textAlign: "right" }}>{formatIDR(d.total)}</Table.Td>
                  <Table.Td>
                    <Badge variant="dot" color={STATUS[d.status]?.color}>{STATUS[d.status]?.label ?? d.status}</Badge>
                  </Table.Td>
                  <Table.Td>
                    <Group gap={4} justify="flex-end">
                      {pdfAction && (
                        <Tooltip label="Cetak PDF">
                          <ActionIcon variant="subtle" color="gray" onClick={() => openPdf(`${endpoint}${d.id}/pdf/`)}>
                            <IconPrinter size={16} />
                          </ActionIcon>
                        </Tooltip>
                      )}
                      {d.status === "draft" && (
                        <>
                          <Tooltip label="Posting"><ActionIcon variant="subtle" color="teal" onClick={() => actionMut.mutate({ id: d.id, action: "post" })}><IconCircleCheck size={16} /></ActionIcon></Tooltip>
                          <Tooltip label="Hapus"><ActionIcon variant="subtle" color="red" onClick={() => actionMut.mutate({ id: d.id, action: "delete" })}><IconTrash size={16} /></ActionIcon></Tooltip>
                        </>
                      )}
                      {d.status === "posted" && (
                        <Tooltip label="Catat pembayaran"><ActionIcon variant="subtle" color="blue" onClick={() => { setPayTarget(d); setPayMethod("Transfer Bank"); }}><IconCash size={16} /></ActionIcon></Tooltip>
                      )}
                    </Group>
                  </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </ScrollArea>
      )}

      {/* Create modal */}
      <Modal opened={opened} onClose={() => setOpened(false)} title={`${docNoun} Baru`} size="xl" centered>
        <Stack>
          <Group grow>
            <Select label={partnerLabel} placeholder={`Pilih ${partnerLabel.toLowerCase()}`} searchable data={partnerOptions}
              value={form.values.partner || null} onChange={onPartnerChange} error={form.errors.partner} />
            <DateInput label="Tanggal" valueFormat="DD/MM/YYYY" {...form.getInputProps("date")} />
            <DateInput label="Jatuh tempo" valueFormat="DD/MM/YYYY" clearable {...form.getInputProps("due_date")} />
          </Group>

          <Divider label="Baris" labelPosition="left" />
          <ScrollArea>
            <Table miw={640} verticalSpacing="xs">
              <Table.Thead>
                <Table.Tr>
                  <Table.Th style={{ width: "24%" }}>Produk</Table.Th>
                  {batchSelect && <Table.Th style={{ width: 190 }}>Batch / ED</Table.Th>}
                  <Table.Th>Keterangan</Table.Th>
                  <Table.Th style={{ width: 80 }}>Qty</Table.Th>
                  <Table.Th style={{ width: 130 }}>Harga</Table.Th>
                  <Table.Th style={{ width: 120 }}>Pajak</Table.Th>
                  <Table.Th />
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {lines.map((_, i) => (
                  <Table.Tr key={i}>
                    <Table.Td>
                      <Select placeholder="—" searchable clearable data={productOptions}
                        value={form.values.lines[i].product || null}
                        onChange={(v) => onProductChange(i, v)} />
                    </Table.Td>
                    {batchSelect && (
                      <Table.Td>
                        <Select placeholder="pilih batch" searchable clearable
                          data={batchOptionsFor(form.values.lines[i].product)}
                          value={form.values.lines[i].batch || null}
                          onChange={(v) => form.setFieldValue(`lines.${i}.batch`, v ?? "")} />
                      </Table.Td>
                    )}
                    <Table.Td><TextInput placeholder="Keterangan" {...form.getInputProps(`lines.${i}.description`)} /></Table.Td>
                    <Table.Td><NumberInput min={0} hideControls {...form.getInputProps(`lines.${i}.quantity`)} /></Table.Td>
                    <Table.Td><NumberInput min={0} thousandSeparator="." decimalSeparator="," hideControls {...form.getInputProps(`lines.${i}.unit_price`)} /></Table.Td>
                    <Table.Td><Select placeholder="—" clearable data={taxOptions} {...form.getInputProps(`lines.${i}.tax_code`)} /></Table.Td>
                    <Table.Td>
                      <ActionIcon color="red" variant="subtle" disabled={lines.length <= 1} onClick={() => form.removeListItem("lines", i)}>
                        <IconTrash size={16} />
                      </ActionIcon>
                    </Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
            </Table>
          </ScrollArea>

          <Group justify="space-between">
            <Button variant="light" size="xs" leftSection={<IconPlus size={14} />} onClick={() => form.insertListItem("lines", emptyLine())}>
              Tambah baris
            </Button>
            <Group gap="lg">
              <Text size="sm">Subtotal: <b>{formatIDR(subtotal)}</b></Text>
              <Text size="sm">PPN: <b>{formatIDR(taxTotal)}</b></Text>
              <Text size="sm">Total: <b>{formatIDR(total)}</b></Text>
            </Group>
          </Group>

          <Button mt="sm" disabled={!valid} loading={createMut.isPending} onClick={() => createMut.mutate()}>
            Simpan Draft
          </Button>
        </Stack>
      </Modal>

      {/* Pay modal */}
      <Modal opened={!!payTarget} onClose={() => setPayTarget(null)} title="Catat Pembayaran" centered>
        {payTarget && (
          <Stack>
            <Text size="sm">{docNoun} <b>{payTarget.number}</b> — {payTarget.partner_name}</Text>
            <Text size="sm">Jumlah: <b>{formatIDR(payTarget.total)}</b></Text>
            <Select label="Metode" data={["Transfer Bank", "Tunai"]} value={payMethod} onChange={(v) => setPayMethod(v ?? "Transfer Bank")} />
            <Button loading={actionMut.isPending} onClick={() => actionMut.mutate({ id: payTarget.id, action: "pay", body: { method: payMethod } })}>
              Tandai Lunas
            </Button>
          </Stack>
        )}
      </Modal>
    </Card>
  );
}
