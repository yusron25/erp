import {
  Card, Group, Button, Badge, Table, ScrollArea, Center, Loader, Text, ActionIcon, Tooltip,
} from "@mantine/core";
import { notifications } from "@mantine/notifications";
import { IconTrash, IconCircleCheck } from "@tabler/icons-react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import dayjs from "dayjs";
import { api } from "../../lib/api";
import { formatIDR } from "../../lib/format";

const EP = "/returns/purchase-returns/";
const REASONS: Record<string, string> = { damaged: "Rusak", expired: "Kedaluwarsa", wrong: "Salah Kirim", other: "Lainnya" };

export default function PurchaseReturnTab() {
  const qc = useQueryClient();
  const { data, isLoading } = useQuery({
    queryKey: [EP],
    queryFn: async () => (await api.get(EP, { params: { page_size: 100, ordering: "-date" } })).data,
  });
  const rows = data?.results ?? [];
  const reload = () => qc.invalidateQueries({ queryKey: [EP] });

  const actMut = useMutation({
    mutationFn: async ({ id, action }: { id: number; action: string }) =>
      action === "delete" ? api.delete(`${EP}${id}/`) : api.post(`${EP}${id}/${action}/`, {}),
    onSuccess: (_r, v) => { reload(); notifications.show({ color: "teal", message: v.action === "post" ? "Retur ke pemasok diposting — stok keluar & hutang berkurang" : "Dihapus" }); },
    onError: (e: any) => notifications.show({ color: "red", message: e?.response?.data?.detail ?? "Aksi gagal" }),
  });

  return (
    <Card withBorder padding={0} radius="md">
      <Group justify="space-between" p="md">
        <Text fw={600}>{rows.length} retur pembelian</Text>
        <Text size="xs" c="dimmed">Dibuat dari Retur Penjualan (tombol “retur ke pemasok”), lalu diposting di sini.</Text>
      </Group>
      {isLoading ? (
        <Center p="xl"><Loader size="sm" /></Center>
      ) : rows.length === 0 ? (
        <Center p="xl"><Text c="dimmed" size="sm">Belum ada retur pembelian.</Text></Center>
      ) : (
        <ScrollArea>
          <Table striped highlightOnHover verticalSpacing="sm" miw={720}>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Nomor</Table.Th><Table.Th>Tanggal</Table.Th><Table.Th>Pemasok</Table.Th>
                <Table.Th>Alasan</Table.Th><Table.Th style={{ textAlign: "right" }}>Total</Table.Th>
                <Table.Th>Status</Table.Th><Table.Th style={{ textAlign: "right" }}>Aksi</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {rows.map((d: any) => (
                <Table.Tr key={d.id}>
                  <Table.Td><Text ff="monospace">{d.number || "—"}</Text></Table.Td>
                  <Table.Td>{dayjs(d.date).format("DD/MM/YYYY")}</Table.Td>
                  <Table.Td>{d.partner_name}</Table.Td>
                  <Table.Td>{REASONS[d.reason] ?? d.reason}</Table.Td>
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
                    </Group>
                  </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </ScrollArea>
      )}
    </Card>
  );
}
