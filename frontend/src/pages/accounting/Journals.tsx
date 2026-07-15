import { useState } from "react";
import {
  Card,
  Table,
  Group,
  Button,
  Badge,
  ScrollArea,
  Modal,
  TextInput,
  Textarea,
  Select,
  NumberInput,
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
  IconArrowBackUp,
  IconAlertTriangle,
} from "@tabler/icons-react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import dayjs from "dayjs";
import { api } from "../../lib/api";
import { useAccounts } from "../../lib/useAccounts";
import { formatIDR } from "../../lib/format";

interface JournalLine {
  account: string;
  description: string;
  debit: number;
  credit: number;
}

function JournalModal({ opened, onClose }: { opened: boolean; onClose: () => void }) {
  const qc = useQueryClient();
  const { data: accounts = [] } = useAccounts({ is_group: false, is_active: true });

  const form = useForm<{ date: Date | null; reference: string; description: string; lines: JournalLine[] }>({
    initialValues: {
      date: new Date(),
      reference: "",
      description: "",
      lines: [
        { account: "", description: "", debit: 0, credit: 0 },
        { account: "", description: "", debit: 0, credit: 0 },
      ],
    },
  });

  const lines = form.values.lines;
  const totalDebit = lines.reduce((s, l) => s + (Number(l.debit) || 0), 0);
  const totalCredit = lines.reduce((s, l) => s + (Number(l.credit) || 0), 0);
  const balanced = totalDebit === totalCredit && totalDebit > 0;
  const filled = lines.filter((l) => l.account).length >= 2;

  const accountData = accounts.map((a) => ({ value: String(a.id), label: `${a.code} - ${a.name}` }));

  const createMut = useMutation({
    mutationFn: async () => {
      const payload = {
        date: dayjs(form.values.date ?? new Date()).format("YYYY-MM-DD"),
        reference: form.values.reference,
        description: form.values.description,
        lines: lines
          .filter((l) => l.account)
          .map((l) => ({
            account: Number(l.account),
            description: l.description,
            debit: Number(l.debit) || 0,
            credit: Number(l.credit) || 0,
          })),
      };
      return api.post("/accounting/journal-entries/", payload);
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["journals"] });
      notifications.show({ color: "teal", message: "Jurnal disimpan sebagai draft" });
      onClose();
    },
    onError: (e: any) =>
      notifications.show({
        color: "red",
        message: e?.response?.data?.detail ?? "Gagal menyimpan jurnal",
      }),
  });

  return (
    <Modal opened={opened} onClose={onClose} title="Jurnal Baru" size="xl" centered>
      <Stack>
        <Group grow>
          <DateInput label="Tanggal" valueFormat="DD/MM/YYYY" {...form.getInputProps("date")} />
          <TextInput label="Referensi" placeholder="No. dokumen" {...form.getInputProps("reference")} />
        </Group>
        <TextInput label="Deskripsi" placeholder="Keterangan jurnal" {...form.getInputProps("description")} />

        <Divider label="Baris Jurnal" labelPosition="left" />

        <ScrollArea>
          <Table miw={620} verticalSpacing="xs">
            <Table.Thead>
              <Table.Tr>
                <Table.Th style={{ width: "40%" }}>Akun</Table.Th>
                <Table.Th>Keterangan</Table.Th>
                <Table.Th style={{ textAlign: "right" }}>Debit</Table.Th>
                <Table.Th style={{ textAlign: "right" }}>Kredit</Table.Th>
                <Table.Th />
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {lines.map((_, i) => (
                <Table.Tr key={i}>
                  <Table.Td>
                    <Select
                      placeholder="Pilih akun"
                      searchable
                      data={accountData}
                      {...form.getInputProps(`lines.${i}.account`)}
                    />
                  </Table.Td>
                  <Table.Td>
                    <TextInput placeholder="—" {...form.getInputProps(`lines.${i}.description`)} />
                  </Table.Td>
                  <Table.Td>
                    <NumberInput
                      min={0}
                      thousandSeparator="."
                      decimalSeparator=","
                      hideControls
                      {...form.getInputProps(`lines.${i}.debit`)}
                    />
                  </Table.Td>
                  <Table.Td>
                    <NumberInput
                      min={0}
                      thousandSeparator="."
                      decimalSeparator=","
                      hideControls
                      {...form.getInputProps(`lines.${i}.credit`)}
                    />
                  </Table.Td>
                  <Table.Td>
                    <ActionIcon
                      color="red"
                      variant="subtle"
                      disabled={lines.length <= 2}
                      onClick={() => form.removeListItem("lines", i)}
                    >
                      <IconTrash size={16} />
                    </ActionIcon>
                  </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </ScrollArea>

        <Group justify="space-between">
          <Button
            variant="light"
            size="xs"
            leftSection={<IconPlus size={14} />}
            onClick={() => form.insertListItem("lines", { account: "", description: "", debit: 0, credit: 0 })}
          >
            Tambah baris
          </Button>
          <Group gap="lg">
            <Text size="sm">Debit: <b>{formatIDR(totalDebit)}</b></Text>
            <Text size="sm">Kredit: <b>{formatIDR(totalCredit)}</b></Text>
            <Badge
              color={balanced ? "teal" : "red"}
              variant="light"
              leftSection={balanced ? <IconCircleCheck size={13} /> : <IconAlertTriangle size={13} />}
            >
              {balanced ? "Balance" : "Belum balance"}
            </Badge>
          </Group>
        </Group>

        <Button
          mt="sm"
          disabled={!balanced || !filled}
          loading={createMut.isPending}
          onClick={() => createMut.mutate()}
        >
          Simpan Draft
        </Button>
      </Stack>
    </Modal>
  );
}

export default function Journals() {
  const qc = useQueryClient();
  const [opened, setOpened] = useState(false);

  const { data, isLoading } = useQuery({
    queryKey: ["journals"],
    queryFn: async () =>
      (await api.get("/accounting/journal-entries/", { params: { page_size: 100, ordering: "-date" } })).data,
  });
  const entries = data?.results ?? [];

  const invalidateAll = () => {
    qc.invalidateQueries({ queryKey: ["journals"] });
    qc.invalidateQueries({ queryKey: ["report"] });
  };

  const actionMut = useMutation({
    mutationFn: async ({ id, action }: { id: number; action: "post" | "unpost" | "delete" }) => {
      if (action === "delete") return api.delete(`/accounting/journal-entries/${id}/`);
      return api.post(`/accounting/journal-entries/${id}/${action}/`);
    },
    onSuccess: (_d, v) => {
      invalidateAll();
      notifications.show({
        color: "teal",
        message: v.action === "post" ? "Jurnal diposting" : v.action === "unpost" ? "Posting dibatalkan" : "Jurnal dihapus",
      });
    },
    onError: (e: any) =>
      notifications.show({ color: "red", message: e?.response?.data?.detail ?? "Aksi gagal" }),
  });

  return (
    <Card withBorder padding={0} radius="md">
      <Group justify="space-between" p="md">
        <Text fw={600}>{entries.length} jurnal</Text>
        <Button leftSection={<IconPlus size={16} />} onClick={() => setOpened(true)}>
          Tambah Jurnal
        </Button>
      </Group>

      {isLoading ? (
        <Center p="xl"><Loader size="sm" /></Center>
      ) : entries.length === 0 ? (
        <Center p="xl"><Text c="dimmed" size="sm">Belum ada jurnal.</Text></Center>
      ) : (
        <ScrollArea>
          <Table striped highlightOnHover verticalSpacing="sm" miw={680}>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Nomor</Table.Th>
                <Table.Th>Tanggal</Table.Th>
                <Table.Th>Deskripsi</Table.Th>
                <Table.Th style={{ textAlign: "right" }}>Nilai</Table.Th>
                <Table.Th>Status</Table.Th>
                <Table.Th style={{ textAlign: "right" }}>Aksi</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {entries.map((e: any) => (
                <Table.Tr key={e.id}>
                  <Table.Td><Text ff="monospace">{e.number || "—"}</Text></Table.Td>
                  <Table.Td>{dayjs(e.date).format("DD/MM/YYYY")}</Table.Td>
                  <Table.Td>{e.description || "—"}</Table.Td>
                  <Table.Td style={{ textAlign: "right" }}>{formatIDR(e.total_debit)}</Table.Td>
                  <Table.Td>
                    <Badge variant="dot" color={e.is_posted ? "teal" : "yellow"}>
                      {e.is_posted ? "Terposting" : "Draft"}
                    </Badge>
                  </Table.Td>
                  <Table.Td>
                    <Group gap={4} justify="flex-end">
                      {e.is_posted ? (
                        <Tooltip label="Batalkan posting">
                          <ActionIcon variant="subtle" color="orange" onClick={() => actionMut.mutate({ id: e.id, action: "unpost" })}>
                            <IconArrowBackUp size={16} />
                          </ActionIcon>
                        </Tooltip>
                      ) : (
                        <>
                          <Tooltip label="Posting">
                            <ActionIcon variant="subtle" color="teal" onClick={() => actionMut.mutate({ id: e.id, action: "post" })}>
                              <IconCircleCheck size={16} />
                            </ActionIcon>
                          </Tooltip>
                          <Tooltip label="Hapus">
                            <ActionIcon variant="subtle" color="red" onClick={() => actionMut.mutate({ id: e.id, action: "delete" })}>
                              <IconTrash size={16} />
                            </ActionIcon>
                          </Tooltip>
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

      {opened && <JournalModal opened={opened} onClose={() => setOpened(false)} />}
    </Card>
  );
}
