import { useState } from "react";
import {
  Card, Group, Button, Badge, Table, ScrollArea, Modal, Select, TextInput, MultiSelect,
  Switch, Stack, ActionIcon, Center, Loader, Text, Tooltip, Alert,
} from "@mantine/core";
import { notifications as notify } from "@mantine/notifications";
import { IconPlus, IconTrash, IconPencil, IconSend, IconInfoCircle } from "@tabler/icons-react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import dayjs from "dayjs";
import { api } from "../../lib/api";

const EP = "/notifications/channels/";
const TYPES = [
  { value: "email", label: "Email" },
  { value: "webhook", label: "Webhook" },
  { value: "telegram", label: "Telegram" },
];

export default function NotificationsTab() {
  const qc = useQueryClient();
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState<any | null>(null);
  const [form, setForm] = useState<any>({ name: "", channel_type: "webhook", events: [], is_active: true, config: {} });

  const { data, isLoading } = useQuery({ queryKey: [EP], queryFn: async () => (await api.get(EP, { params: { page_size: 100 } })).data });
  const eventsQ = useQuery({ queryKey: ["notif-events"], queryFn: async () => (await api.get("/notifications/events/")).data });
  const logsQ = useQuery({ queryKey: ["notif-logs"], queryFn: async () => (await api.get("/notifications/logs/", { params: { page_size: 20 } })).data });

  const channels = data?.results ?? [];
  const eventOptions = (eventsQ.data?.events ?? []).map((e: any) => ({ value: e.key, label: e.label }));
  const reload = () => { qc.invalidateQueries({ queryKey: [EP] }); qc.invalidateQueries({ queryKey: ["notif-logs"] }); };

  const openCreate = () => { setEditing(null); setForm({ name: "", channel_type: "webhook", events: [], is_active: true, config: {} }); setOpen(true); };
  const openEdit = (row: any) => { setEditing(row); setForm({ ...row, config: row.config || {}, events: row.events || [] }); setOpen(true); };
  const setCfg = (k: string, v: string) => setForm((f: any) => ({ ...f, config: { ...f.config, [k]: v } }));

  const saveMut = useMutation({
    mutationFn: async () => {
      const payload = { name: form.name, channel_type: form.channel_type, events: form.events, is_active: form.is_active, config: form.config };
      return editing ? api.patch(`${EP}${editing.id}/`, payload) : api.post(EP, payload);
    },
    onSuccess: () => { reload(); setOpen(false); notify.show({ color: "teal", message: "Channel disimpan" }); },
    onError: (e: any) => notify.show({ color: "red", message: e?.response?.data?.detail ?? "Gagal menyimpan" }),
  });

  const delMut = useMutation({
    mutationFn: async (id: number) => api.delete(`${EP}${id}/`),
    onSuccess: () => { reload(); notify.show({ color: "teal", message: "Dihapus" }); },
  });

  const testMut = useMutation({
    mutationFn: async (id: number) => api.post(`${EP}${id}/test/`, {}),
    onSuccess: () => { logsQ.refetch(); notify.show({ color: "teal", message: "Pesan uji terkirim" }); },
    onError: (e: any) => { logsQ.refetch(); notify.show({ color: "red", message: `Uji gagal: ${e?.response?.data?.detail ?? ""}`.slice(0, 120) }); },
  });

  const logs = logsQ.data?.results ?? [];

  return (
    <Stack>
      <Card withBorder padding={0} radius="md">
        <Group justify="space-between" p="md">
          <Text fw={600}>Channel Notifikasi</Text>
          <Button leftSection={<IconPlus size={16} />} onClick={openCreate}>Tambah Channel</Button>
        </Group>
        {isLoading ? (
          <Center p="xl"><Loader size="sm" /></Center>
        ) : channels.length === 0 ? (
          <Center p="xl"><Text c="dimmed" size="sm">Belum ada channel. Tambahkan email, webhook, atau Telegram.</Text></Center>
        ) : (
          <ScrollArea>
            <Table striped highlightOnHover verticalSpacing="sm" miw={620}>
              <Table.Thead><Table.Tr>
                <Table.Th>Nama</Table.Th><Table.Th>Tipe</Table.Th><Table.Th>Event</Table.Th>
                <Table.Th>Aktif</Table.Th><Table.Th style={{ textAlign: "right" }}>Aksi</Table.Th>
              </Table.Tr></Table.Thead>
              <Table.Tbody>
                {channels.map((c: any) => (
                  <Table.Tr key={c.id}>
                    <Table.Td>{c.name}</Table.Td>
                    <Table.Td><Badge variant="light">{c.channel_type}</Badge></Table.Td>
                    <Table.Td><Text size="xs" c="dimmed">{(c.events || []).length ? `${c.events.length} event` : "semua event"}</Text></Table.Td>
                    <Table.Td><Badge variant="dot" color={c.is_active ? "teal" : "gray"}>{c.is_active ? "Aktif" : "Off"}</Badge></Table.Td>
                    <Table.Td>
                      <Group gap={4} justify="flex-end">
                        <Tooltip label="Kirim uji"><ActionIcon variant="subtle" color="blue" loading={testMut.isPending} onClick={() => testMut.mutate(c.id)}><IconSend size={16} /></ActionIcon></Tooltip>
                        <ActionIcon variant="subtle" onClick={() => openEdit(c)}><IconPencil size={16} /></ActionIcon>
                        <ActionIcon variant="subtle" color="red" onClick={() => delMut.mutate(c.id)}><IconTrash size={16} /></ActionIcon>
                      </Group>
                    </Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
            </Table>
          </ScrollArea>
        )}
      </Card>

      <Card withBorder padding={0} radius="md">
        <Text fw={600} p="md" pb="xs">Log Pengiriman Terakhir</Text>
        {logs.length === 0 ? (
          <Center p="lg"><Text c="dimmed" size="sm">Belum ada log.</Text></Center>
        ) : (
          <ScrollArea>
            <Table verticalSpacing="xs" miw={560}>
              <Table.Thead><Table.Tr>
                <Table.Th>Waktu</Table.Th><Table.Th>Channel</Table.Th><Table.Th>Event</Table.Th>
                <Table.Th>Status</Table.Th><Table.Th>Detail</Table.Th>
              </Table.Tr></Table.Thead>
              <Table.Tbody>
                {logs.map((l: any) => (
                  <Table.Tr key={l.id}>
                    <Table.Td>{dayjs(l.created_at).format("DD/MM HH:mm")}</Table.Td>
                    <Table.Td>{l.channel_name ?? "—"}</Table.Td>
                    <Table.Td>{l.event}</Table.Td>
                    <Table.Td><Badge variant="light" color={l.status === "sent" ? "teal" : "red"}>{l.status}</Badge></Table.Td>
                    <Table.Td><Text size="xs" c="dimmed" lineClamp={1}>{l.detail}</Text></Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
            </Table>
          </ScrollArea>
        )}
      </Card>

      <Modal opened={open} onClose={() => setOpen(false)} title={editing ? "Edit Channel" : "Channel Baru"} centered>
        <Stack>
          <TextInput label="Nama" value={form.name} onChange={(e) => setForm({ ...form, name: e.currentTarget.value })} />
          <Select label="Tipe" data={TYPES} value={form.channel_type} onChange={(v) => setForm({ ...form, channel_type: v ?? "webhook" })} />
          {form.channel_type === "email" && (
            <TextInput label="Penerima (pisah koma)" placeholder="a@x.com, b@y.com" value={form.config.recipients ?? ""} onChange={(e) => setCfg("recipients", e.currentTarget.value)} />
          )}
          {form.channel_type === "webhook" && (
            <TextInput label="URL Webhook" placeholder="https://…" value={form.config.url ?? ""} onChange={(e) => setCfg("url", e.currentTarget.value)} />
          )}
          {form.channel_type === "telegram" && (
            <>
              <TextInput label="Bot Token" value={form.config.bot_token ?? ""} onChange={(e) => setCfg("bot_token", e.currentTarget.value)} />
              <TextInput label="Chat ID" value={form.config.chat_id ?? ""} onChange={(e) => setCfg("chat_id", e.currentTarget.value)} />
              <Alert icon={<IconInfoCircle size={16} />} color="blue" p="xs">
                <Text size="xs">Buat bot via @BotFather, lalu ambil chat_id dari @userinfobot.</Text>
              </Alert>
            </>
          )}
          <MultiSelect label="Event (kosong = semua)" data={eventOptions} value={form.events} onChange={(v) => setForm({ ...form, events: v })} searchable clearable />
          <Switch label="Aktif" checked={form.is_active} onChange={(e) => setForm({ ...form, is_active: e.currentTarget.checked })} />
          <Button loading={saveMut.isPending} onClick={() => saveMut.mutate()}>Simpan</Button>
        </Stack>
      </Modal>
    </Stack>
  );
}
