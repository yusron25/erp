import { useState } from "react";
import {
  Card, Group, Button, Badge, Table, ScrollArea, Modal, Select, Text, Stack,
  NumberInput, ActionIcon, Center, Loader, Tooltip, Divider,
} from "@mantine/core";
import { DateInput } from "@mantine/dates";
import { notifications } from "@mantine/notifications";
import { IconPlus, IconTrash, IconCircleCheck, IconListCheck, IconRefresh } from "@tabler/icons-react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import dayjs from "dayjs";
import { api } from "../../lib/api";
import { formatNum } from "../../lib/format";

const EP = "/inventory/opnames/";

export default function OpnameTab() {
  const qc = useQueryClient();
  const [createOpen, setCreateOpen] = useState(false);
  const [detail, setDetail] = useState<any | null>(null);
  const [wh, setWh] = useState("");
  const [dt, setDt] = useState<Date | null>(new Date());
  const [note, setNote] = useState("");
  const [counts, setCounts] = useState<Record<number, number>>({});

  const { data, isLoading } = useQuery({
    queryKey: [EP],
    queryFn: async () => (await api.get(EP, { params: { page_size: 100, ordering: "-date" } })).data,
  });
  const warehouses = useQuery({
    queryKey: ["inventory-warehouses", "options"],
    queryFn: async () => (await api.get("/inventory/warehouses/", { params: { page_size: 1000 } })).data,
  });
  const whOptions = (warehouses.data?.results ?? []).map((w: any) => ({ value: String(w.id), label: w.name }));
  const rows = data?.results ?? [];

  const reload = () => qc.invalidateQueries({ queryKey: [EP] });

  const createMut = useMutation({
    mutationFn: async () =>
      (await api.post(EP, { warehouse: Number(wh), date: dayjs(dt ?? new Date()).format("YYYY-MM-DD"), note, lines: [] })).data,
    onSuccess: (d) => { reload(); setCreateOpen(false); setNote(""); openDetail(d); notifications.show({ color: "teal", message: "Opname draft dibuat" }); },
    onError: (e: any) => notifications.show({ color: "red", message: e?.response?.data?.detail ?? "Gagal membuat" }),
  });

  const openDetail = async (row: any) => {
    const full = (await api.get(`${EP}${row.id}/`)).data;
    setDetail(full);
    setCounts(Object.fromEntries(full.lines.map((l: any) => [l.id, Number(l.counted_qty)])));
  };

  const genMut = useMutation({
    mutationFn: async (id: number) => (await api.post(`${EP}${id}/generate-lines/`, {})).data,
    onSuccess: (d) => { setDetail(d); setCounts(Object.fromEntries(d.lines.map((l: any) => [l.id, Number(l.counted_qty)]))); notifications.show({ color: "teal", message: "Baris diisi dari stok sistem" }); },
    onError: () => notifications.show({ color: "red", message: "Gagal mengisi baris" }),
  });

  const saveMut = useMutation({
    mutationFn: async () => {
      const lines = detail.lines.map((l: any) => ({
        product: l.product, batch: l.batch, system_qty: l.system_qty, counted_qty: counts[l.id] ?? l.counted_qty,
      }));
      return (await api.patch(`${EP}${detail.id}/`, { warehouse: detail.warehouse, date: detail.date, note: detail.note, lines })).data;
    },
    onSuccess: (d) => { setDetail(d); setCounts(Object.fromEntries(d.lines.map((l: any) => [l.id, Number(l.counted_qty)]))); reload(); notifications.show({ color: "teal", message: "Hitungan disimpan" }); },
    onError: () => notifications.show({ color: "red", message: "Gagal menyimpan" }),
  });

  const postMut = useMutation({
    mutationFn: async (id: number) => {
      // Simpan hitungan fisik terkini dulu agar selisih benar-benar terbukukan
      // (tombol Posting tak lagi mengandalkan operator menekan "Simpan Hitungan").
      const lines = detail.lines.map((l: any) => ({
        product: l.product, batch: l.batch, system_qty: l.system_qty, counted_qty: counts[l.id] ?? l.counted_qty,
      }));
      await api.patch(`${EP}${id}/`, { warehouse: detail.warehouse, date: detail.date, note: detail.note, lines });
      return (await api.post(`${EP}${id}/post/`, {})).data;
    },
    onSuccess: () => { reload(); setDetail(null); notifications.show({ color: "teal", message: "Opname diposting — selisih dibukukan" }); },
    onError: (e: any) => notifications.show({ color: "red", message: e?.response?.data?.detail ?? "Gagal posting" }),
  });

  const delMut = useMutation({
    mutationFn: async (id: number) => api.delete(`${EP}${id}/`),
    onSuccess: () => { reload(); notifications.show({ color: "teal", message: "Dihapus" }); },
    onError: (e: any) => notifications.show({ color: "red", message: e?.response?.data?.detail ?? "Gagal menghapus" }),
  });

  return (
    <Card withBorder padding={0} radius="md">
      <Group justify="space-between" p="md">
        <Text fw={600}>{rows.length} opname</Text>
        <Button leftSection={<IconPlus size={16} />} onClick={() => { setWh(whOptions[0]?.value ?? ""); setDt(new Date()); setCreateOpen(true); }}>
          Opname Baru
        </Button>
      </Group>

      {isLoading ? (
        <Center p="xl"><Loader size="sm" /></Center>
      ) : rows.length === 0 ? (
        <Center p="xl"><Text c="dimmed" size="sm">Belum ada stok opname.</Text></Center>
      ) : (
        <ScrollArea>
          <Table striped highlightOnHover verticalSpacing="sm" miw={640}>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Nomor</Table.Th><Table.Th>Tanggal</Table.Th><Table.Th>Gudang</Table.Th>
                <Table.Th>Status</Table.Th><Table.Th style={{ textAlign: "right" }}>Aksi</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {rows.map((d: any) => (
                <Table.Tr key={d.id} style={{ cursor: "pointer" }}>
                  <Table.Td onClick={() => openDetail(d)}><Text ff="monospace">{d.number || "— draft —"}</Text></Table.Td>
                  <Table.Td onClick={() => openDetail(d)}>{dayjs(d.date).format("DD/MM/YYYY")}</Table.Td>
                  <Table.Td onClick={() => openDetail(d)}>{d.warehouse_name}</Table.Td>
                  <Table.Td onClick={() => openDetail(d)}>
                    <Badge variant="dot" color={d.status === "posted" ? "teal" : "yellow"}>{d.status === "posted" ? "Terposting" : "Draft"}</Badge>
                  </Table.Td>
                  <Table.Td>
                    <Group gap={4} justify="flex-end">
                      <Tooltip label="Buka"><ActionIcon variant="subtle" onClick={() => openDetail(d)}><IconListCheck size={16} /></ActionIcon></Tooltip>
                      {d.status === "draft" && (
                        <Tooltip label="Hapus"><ActionIcon variant="subtle" color="red" onClick={() => delMut.mutate(d.id)}><IconTrash size={16} /></ActionIcon></Tooltip>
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
      <Modal opened={createOpen} onClose={() => setCreateOpen(false)} title="Stok Opname Baru" centered>
        <Stack>
          <Select label="Gudang" data={whOptions} value={wh} onChange={(v) => setWh(v ?? "")} searchable />
          <DateInput label="Tanggal" valueFormat="DD/MM/YYYY" value={dt} onChange={setDt} />
          <Button disabled={!wh} loading={createMut.isPending} onClick={() => createMut.mutate()}>Buat Draft</Button>
        </Stack>
      </Modal>

      {/* Detail modal */}
      <Modal opened={!!detail} onClose={() => setDetail(null)} title={`Opname ${detail?.number || "(draft)"}`} size="xl" centered>
        {detail && (
          <Stack>
            <Group justify="space-between">
              <Text size="sm">{detail.warehouse_name} · {dayjs(detail.date).format("DD/MM/YYYY")}</Text>
              <Badge variant="dot" color={detail.status === "posted" ? "teal" : "yellow"}>{detail.status === "posted" ? "Terposting" : "Draft"}</Badge>
            </Group>
            {detail.status === "draft" && (
              <Button variant="light" size="xs" leftSection={<IconRefresh size={14} />} loading={genMut.isPending} onClick={() => genMut.mutate(detail.id)} w="fit-content">
                Isi dari stok sistem
              </Button>
            )}
            <Divider label="Baris hitung fisik" labelPosition="left" />
            <ScrollArea.Autosize mah={360}>
              <Table verticalSpacing="xs" miw={520}>
                <Table.Thead>
                  <Table.Tr>
                    <Table.Th>Produk</Table.Th>
                    <Table.Th style={{ textAlign: "right" }}>Sistem</Table.Th>
                    <Table.Th style={{ width: 130 }}>Fisik (hitung)</Table.Th>
                    <Table.Th style={{ textAlign: "right" }}>Selisih</Table.Th>
                  </Table.Tr>
                </Table.Thead>
                <Table.Tbody>
                  {detail.lines.map((l: any) => {
                    const counted = counts[l.id] ?? Number(l.counted_qty);
                    const diff = counted - Number(l.system_qty);
                    return (
                      <Table.Tr key={l.id}>
                        <Table.Td>{l.product_name}</Table.Td>
                        <Table.Td style={{ textAlign: "right" }}>{formatNum(l.system_qty)}</Table.Td>
                        <Table.Td>
                          {detail.status === "draft" ? (
                            <NumberInput size="xs" hideControls value={counted} onChange={(v) => setCounts({ ...counts, [l.id]: Number(v) || 0 })} />
                          ) : formatNum(l.counted_qty)}
                        </Table.Td>
                        <Table.Td style={{ textAlign: "right" }}>
                          <Text c={diff === 0 ? "dimmed" : diff > 0 ? "teal" : "red"} fw={600} size="sm">
                            {diff > 0 ? "+" : ""}{formatNum(diff)}
                          </Text>
                        </Table.Td>
                      </Table.Tr>
                    );
                  })}
                  {detail.lines.length === 0 && (
                    <Table.Tr><Table.Td colSpan={4}><Text c="dimmed" size="sm" ta="center" py="md">Belum ada baris — klik "Isi dari stok sistem".</Text></Table.Td></Table.Tr>
                  )}
                </Table.Tbody>
              </Table>
            </ScrollArea.Autosize>
            {detail.status === "draft" && (
              <Group justify="flex-end">
                <Button variant="default" loading={saveMut.isPending} onClick={() => saveMut.mutate()}>Simpan Hitungan</Button>
                <Button color="teal" leftSection={<IconCircleCheck size={16} />} disabled={detail.lines.length === 0}
                  loading={postMut.isPending} onClick={() => postMut.mutate(detail.id)}>
                  Posting (bukukan selisih)
                </Button>
              </Group>
            )}
          </Stack>
        )}
      </Modal>
    </Card>
  );
}
