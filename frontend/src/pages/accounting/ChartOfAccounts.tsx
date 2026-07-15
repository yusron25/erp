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
  Select,
  Switch,
  Stack,
  ActionIcon,
  Center,
  Loader,
  Text,
} from "@mantine/core";
import { useForm } from "@mantine/form";
import { notifications } from "@mantine/notifications";
import { IconPlus, IconPencil } from "@tabler/icons-react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../../lib/api";
import { useAccounts, type Account } from "../../lib/useAccounts";
import { ACCOUNT_TYPES, accountTypeColor, accountTypeLabel } from "../../lib/format";

export default function ChartOfAccounts() {
  const qc = useQueryClient();
  const { data: accounts = [], isLoading } = useAccounts();
  const [opened, setOpened] = useState(false);
  const [editing, setEditing] = useState<Account | null>(null);

  const form = useForm({
    initialValues: {
      code: "",
      name: "",
      account_type: "asset",
      parent: "" as string,
      is_group: false,
      is_active: true,
    },
    validate: {
      code: (v) => (v ? null : "Wajib diisi"),
      name: (v) => (v ? null : "Wajib diisi"),
    },
  });

  const openCreate = () => {
    setEditing(null);
    form.setValues({ code: "", name: "", account_type: "asset", parent: "", is_group: false, is_active: true });
    setOpened(true);
  };

  const openEdit = (a: Account) => {
    setEditing(a);
    form.setValues({
      code: a.code,
      name: a.name,
      account_type: a.account_type,
      parent: a.parent ? String(a.parent) : "",
      is_group: a.is_group,
      is_active: a.is_active,
    });
    setOpened(true);
  };

  const mutation = useMutation({
    mutationFn: async (values: typeof form.values) => {
      const payload = { ...values, parent: values.parent ? Number(values.parent) : null };
      if (editing) return api.patch(`/accounting/accounts/${editing.id}/`, payload);
      return api.post("/accounting/accounts/", payload);
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["accounts"] });
      notifications.show({ color: "teal", message: editing ? "Akun diperbarui" : "Akun ditambahkan" });
      setOpened(false);
    },
    onError: () => notifications.show({ color: "red", message: "Gagal menyimpan akun" }),
  });

  return (
    <Card withBorder padding={0} radius="md">
      <Group justify="space-between" p="md">
        <Text fw={600}>{accounts.length} akun</Text>
        <Button leftSection={<IconPlus size={16} />} onClick={openCreate}>
          Tambah Akun
        </Button>
      </Group>

      {isLoading ? (
        <Center p="xl"><Loader size="sm" /></Center>
      ) : (
        <ScrollArea>
          <Table striped highlightOnHover verticalSpacing="sm" miw={640}>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Kode</Table.Th>
                <Table.Th>Nama Akun</Table.Th>
                <Table.Th>Tipe</Table.Th>
                <Table.Th>Grup</Table.Th>
                <Table.Th>Status</Table.Th>
                <Table.Th />
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {accounts.map((a) => (
                <Table.Tr key={a.id}>
                  <Table.Td><Text ff="monospace">{a.code}</Text></Table.Td>
                  <Table.Td style={{ paddingLeft: a.is_group ? 12 : 28 }}>
                    <Text fw={a.is_group ? 700 : 400}>{a.name}</Text>
                  </Table.Td>
                  <Table.Td>
                    <Badge variant="light" color={accountTypeColor(a.account_type)}>
                      {accountTypeLabel(a.account_type)}
                    </Badge>
                  </Table.Td>
                  <Table.Td>{a.is_group ? <Badge variant="dot" color="gray">Grup</Badge> : "—"}</Table.Td>
                  <Table.Td>
                    <Badge variant="dot" color={a.is_active ? "teal" : "gray"}>
                      {a.is_active ? "Aktif" : "Nonaktif"}
                    </Badge>
                  </Table.Td>
                  <Table.Td>
                    <ActionIcon variant="subtle" onClick={() => openEdit(a)}>
                      <IconPencil size={16} />
                    </ActionIcon>
                  </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </ScrollArea>
      )}

      <Modal opened={opened} onClose={() => setOpened(false)} title={editing ? "Edit Akun" : "Tambah Akun"} centered>
        <form onSubmit={form.onSubmit((v) => mutation.mutate(v))}>
          <Stack>
            <TextInput label="Kode Akun" placeholder="1-1110" {...form.getInputProps("code")} />
            <TextInput label="Nama Akun" placeholder="Kas" {...form.getInputProps("name")} />
            <Select
              label="Tipe Akun"
              data={ACCOUNT_TYPES.map((t) => ({ value: t.value, label: t.label }))}
              {...form.getInputProps("account_type")}
            />
            <Select
              label="Induk (opsional)"
              placeholder="Tidak ada"
              clearable
              searchable
              data={accounts
                .filter((a) => a.id !== editing?.id)
                .map((a) => ({ value: String(a.id), label: `${a.code} - ${a.name}` }))}
              {...form.getInputProps("parent")}
            />
            <Group>
              <Switch label="Akun grup (header)" {...form.getInputProps("is_group", { type: "checkbox" })} />
              <Switch label="Aktif" {...form.getInputProps("is_active", { type: "checkbox" })} />
            </Group>
            <Button type="submit" loading={mutation.isPending} mt="sm">
              Simpan
            </Button>
          </Stack>
        </form>
      </Modal>
    </Card>
  );
}
