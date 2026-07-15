import { useState } from "react";
import {
  Card,
  Table,
  Group,
  Button,
  Badge,
  ScrollArea,
  Center,
  Loader,
  Text,
  SegmentedControl,
  Modal,
  TextInput,
  Select,
  Stack,
  ActionIcon,
  Tooltip,
} from "@mantine/core";
import { DateInput } from "@mantine/dates";
import { notifications } from "@mantine/notifications";
import { IconRefresh, IconDownload, IconPencil } from "@tabler/icons-react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import dayjs from "dayjs";
import { api } from "../../lib/api";
import { formatIDR } from "../../lib/format";

const STATUS: Record<string, { label: string; color: string }> = {
  draft: { label: "Draft", color: "yellow" },
  issued: { label: "Terbit", color: "teal" },
  reported: { label: "Dilaporkan", color: "blue" },
};

export default function FakturPajakTab() {
  const qc = useQueryClient();
  const [nature, setNature] = useState("output");
  const [from, setFrom] = useState<Date | null>(null);
  const [to, setTo] = useState<Date | null>(null);
  const [editTarget, setEditTarget] = useState<any | null>(null);
  const [editNumber, setEditNumber] = useState("");
  const [editStatus, setEditStatus] = useState("issued");

  const { data, isLoading } = useQuery({
    queryKey: ["faktur-pajak", nature],
    queryFn: async () =>
      (await api.get("/tax/faktur-pajak/", { params: { nature, page_size: 200, ordering: "-date" } })).data,
  });
  const rows = data?.results ?? [];
  const fmt = () => ({
    date_from: from ? dayjs(from).format("YYYY-MM-DD") : undefined,
    date_to: to ? dayjs(to).format("YYYY-MM-DD") : undefined,
  });

  const genMut = useMutation({
    mutationFn: async () => api.post("/tax/faktur-pajak/generate/", { nature, ...fmt() }),
    onSuccess: (res: any) => {
      qc.invalidateQueries({ queryKey: ["faktur-pajak"] });
      qc.invalidateQueries({ queryKey: ["tax-recap"] });
      notifications.show({ color: "teal", message: `${res.data.created} Faktur Pajak dibuat` });
    },
    onError: () => notifications.show({ color: "red", message: "Gagal generate" }),
  });

  const editMut = useMutation({
    mutationFn: async () =>
      api.patch(`/tax/faktur-pajak/${editTarget.id}/`, { faktur_number: editNumber, status: editStatus }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["faktur-pajak"] });
      notifications.show({ color: "teal", message: "Faktur Pajak diperbarui" });
      setEditTarget(null);
    },
    onError: () => notifications.show({ color: "red", message: "Gagal menyimpan" }),
  });

  const exportCsv = async () => {
    try {
      const res = await api.get("/tax/efaktur/export-csv/", { params: fmt(), responseType: "blob" });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement("a");
      a.href = url;
      a.download = "efaktur_keluaran.csv";
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch {
      notifications.show({ color: "red", message: "Gagal ekspor CSV" });
    }
  };

  const openEdit = (r: any) => {
    setEditTarget(r);
    setEditNumber(r.faktur_number || "");
    setEditStatus(r.status === "draft" ? "issued" : r.status);
  };

  return (
    <Card withBorder padding={0} radius="md">
      <Group justify="space-between" p="md" wrap="wrap">
        <SegmentedControl
          value={nature}
          onChange={setNature}
          data={[{ label: "Keluaran", value: "output" }, { label: "Masukan", value: "input" }]}
        />
        <Group gap="sm">
          <DateInput placeholder="Dari" valueFormat="DD/MM/YYYY" clearable value={from} onChange={setFrom} w={140} />
          <DateInput placeholder="Sampai" valueFormat="DD/MM/YYYY" clearable value={to} onChange={setTo} w={140} />
          <Button variant="light" leftSection={<IconRefresh size={16} />} loading={genMut.isPending} onClick={() => genMut.mutate()}>
            Generate
          </Button>
          {nature === "output" && (
            <Button variant="light" color="teal" leftSection={<IconDownload size={16} />} onClick={exportCsv}>
              Ekspor e-Faktur
            </Button>
          )}
        </Group>
      </Group>

      {isLoading ? (
        <Center p="xl"><Loader size="sm" /></Center>
      ) : rows.length === 0 ? (
        <Center p="xl"><Text c="dimmed" size="sm">Belum ada Faktur Pajak. Klik "Generate" untuk membuat dari transaksi terposting.</Text></Center>
      ) : (
        <ScrollArea>
          <Table striped highlightOnHover verticalSpacing="sm" miw={760}>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>No. Faktur Pajak</Table.Th>
                <Table.Th>Tanggal</Table.Th>
                <Table.Th>Lawan Transaksi</Table.Th>
                <Table.Th>Sumber</Table.Th>
                <Table.Th style={{ textAlign: "right" }}>DPP</Table.Th>
                <Table.Th style={{ textAlign: "right" }}>PPN</Table.Th>
                <Table.Th>Status</Table.Th>
                <Table.Th />
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {rows.map((r: any) => (
                <Table.Tr key={r.id}>
                  <Table.Td><Text ff="monospace" size="sm">{r.faktur_number || "—"}</Text></Table.Td>
                  <Table.Td>{dayjs(r.date).format("DD/MM/YYYY")}</Table.Td>
                  <Table.Td>{r.partner_name}</Table.Td>
                  <Table.Td><Text size="sm" c="dimmed">{r.source_number || "—"}</Text></Table.Td>
                  <Table.Td style={{ textAlign: "right" }}>{formatIDR(r.dpp)}</Table.Td>
                  <Table.Td style={{ textAlign: "right" }}>{formatIDR(r.ppn)}</Table.Td>
                  <Table.Td><Badge variant="dot" color={STATUS[r.status]?.color}>{STATUS[r.status]?.label ?? r.status}</Badge></Table.Td>
                  <Table.Td>
                    <Tooltip label="Isi nomor / status">
                      <ActionIcon variant="subtle" onClick={() => openEdit(r)}><IconPencil size={16} /></ActionIcon>
                    </Tooltip>
                  </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </ScrollArea>
      )}

      <Modal opened={!!editTarget} onClose={() => setEditTarget(null)} title="Faktur Pajak" centered>
        <Stack>
          <TextInput label="Nomor Faktur Pajak" placeholder="010.000-00.00000000" value={editNumber} onChange={(e) => setEditNumber(e.currentTarget.value)} />
          <Select label="Status" data={[{ value: "draft", label: "Draft" }, { value: "issued", label: "Terbit" }, { value: "reported", label: "Dilaporkan" }]} value={editStatus} onChange={(v) => setEditStatus(v ?? "issued")} />
          <Button loading={editMut.isPending} onClick={() => editMut.mutate()}>Simpan</Button>
        </Stack>
      </Modal>
    </Card>
  );
}
