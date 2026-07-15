import { useState, type ReactNode } from "react";
import {
  Card,
  Table,
  TextInput,
  PasswordInput,
  Textarea,
  NumberInput,
  Select,
  Switch,
  Group,
  Button,
  Badge,
  ScrollArea,
  Modal,
  Stack,
  Grid,
  ActionIcon,
  Center,
  Loader,
  Text,
} from "@mantine/core";
import { DateInput } from "@mantine/dates";
import { useForm } from "@mantine/form";
import { notifications } from "@mantine/notifications";
import { IconSearch, IconPlus, IconPencil, IconTrash } from "@tabler/icons-react";
import { useMutation, useQuery, useQueryClient, keepPreviousData } from "@tanstack/react-query";
import dayjs from "dayjs";
import { api } from "../lib/api";

export interface Column {
  key: string;
  label: string;
  render?: (row: any) => ReactNode;
  align?: "left" | "right" | "center";
}

export interface FormField {
  name: string;
  label: string;
  type: "text" | "textarea" | "number" | "email" | "password" | "select" | "switch" | "date";
  required?: boolean;
  options?: { value: string; label: string }[];
  placeholder?: string;
  span?: number; // 6 = half, 12 = full (default 6)
  thousand?: boolean;
  help?: string;
}

interface Props {
  title: string;
  endpoint: string;
  columns: Column[];
  fields: FormField[];
  defaultValues: Record<string, any>;
  searchPlaceholder?: string;
  pageSize?: number;
  extraActions?: (row: any) => ReactNode;
}

function extractError(e: any): string {
  const d = e?.response?.data;
  if (!d) return "Operasi gagal";
  if (typeof d === "string") return d;
  if (d.detail) return d.detail;
  const first = Object.entries(d)[0];
  if (first) return `${first[0]}: ${Array.isArray(first[1]) ? first[1][0] : first[1]}`;
  return "Operasi gagal";
}

export function CrudTable({ title, endpoint, columns, fields, defaultValues, searchPlaceholder, pageSize = 100, extraActions }: Props) {
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [opened, setOpened] = useState(false);
  const [editing, setEditing] = useState<any | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<any | null>(null);

  const { data, isLoading } = useQuery({
    queryKey: [endpoint, search],
    queryFn: async () =>
      (await api.get(endpoint, { params: { search: search || undefined, page_size: pageSize } })).data,
    placeholderData: keepPreviousData,
  });
  const rows = data?.results ?? [];

  const form = useForm({
    initialValues: defaultValues,
    validate: Object.fromEntries(
      fields
        .filter((f) => f.required)
        .map((f) => [f.name, (v: any) => (v !== "" && v !== null && v !== undefined ? null : "Wajib diisi")]),
    ),
  });

  const openCreate = () => {
    setEditing(null);
    form.setValues(defaultValues);
    form.reset();
    form.setValues(defaultValues);
    setOpened(true);
  };

  const openEdit = (row: any) => {
    setEditing(row);
    const vals: Record<string, any> = { ...defaultValues };
    fields.forEach((f) => {
      let v = row[f.name];
      if (f.type === "select" && v !== null && v !== undefined) v = String(v);
      if (f.type === "password") v = "";
      if (v !== undefined && v !== null) vals[f.name] = v;
    });
    form.setValues(vals);
    setOpened(true);
  };

  const save = useMutation({
    mutationFn: async (values: Record<string, any>) => {
      const payload: Record<string, any> = {};
      fields.forEach((f) => {
        let v = values[f.name];
        if (f.type === "select" && v === "") v = null;
        if (f.type === "password" && !v) return; // jangan kirim password kosong saat edit
        payload[f.name] = v;
      });
      if (editing) return api.patch(`${endpoint}${editing.id}/`, payload);
      return api.post(endpoint, payload);
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: [endpoint] });
      notifications.show({ color: "teal", message: editing ? `${title} diperbarui` : `${title} ditambahkan` });
      setOpened(false);
    },
    onError: (e: any) => notifications.show({ color: "red", message: extractError(e) }),
  });

  const del = useMutation({
    mutationFn: async (id: number) => api.delete(`${endpoint}${id}/`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: [endpoint] });
      notifications.show({ color: "teal", message: `${title} dihapus` });
      setDeleteTarget(null);
    },
    onError: (e: any) =>
      notifications.show({ color: "red", message: e?.response?.data?.detail ?? "Gagal menghapus (mungkin masih dipakai data lain)" }),
  });

  const renderField = (f: FormField) => {
    const common = { label: f.label, placeholder: f.placeholder, description: f.help };
    if (f.type === "select")
      return <Select {...common} data={f.options ?? []} searchable clearable={!f.required} {...form.getInputProps(f.name)} />;
    if (f.type === "switch")
      return <Switch label={f.label} mt="md" {...form.getInputProps(f.name, { type: "checkbox" })} />;
    if (f.type === "date") {
      const v = form.values[f.name];
      return (
        <DateInput
          {...common}
          valueFormat="DD/MM/YYYY"
          value={v ? new Date(v) : null}
          onChange={(d) => form.setFieldValue(f.name, d ? dayjs(d).format("YYYY-MM-DD") : "")}
          error={form.errors[f.name]}
        />
      );
    }
    if (f.type === "textarea") return <Textarea {...common} autosize minRows={2} {...form.getInputProps(f.name)} />;
    if (f.type === "number")
      return <NumberInput {...common} min={0} thousandSeparator={f.thousand ? "." : undefined} decimalSeparator="," hideControls {...form.getInputProps(f.name)} />;
    if (f.type === "password") return <PasswordInput {...common} {...form.getInputProps(f.name)} />;
    return <TextInput {...common} type={f.type === "email" ? "email" : "text"} {...form.getInputProps(f.name)} />;
  };

  return (
    <Card withBorder padding={0} radius="md">
      <Group justify="space-between" p="md">
        <TextInput
          placeholder={searchPlaceholder ?? "Cari…"}
          leftSection={<IconSearch size={15} />}
          value={search}
          onChange={(e) => setSearch(e.currentTarget.value)}
          w={280}
        />
        <Group>
          {data && <Badge variant="light" color="gray" size="lg">{data.count} data</Badge>}
          <Button leftSection={<IconPlus size={16} />} onClick={openCreate}>Tambah</Button>
        </Group>
      </Group>

      {isLoading ? (
        <Center p="xl"><Loader size="sm" /></Center>
      ) : rows.length === 0 ? (
        <Center p="xl"><Text c="dimmed" size="sm">Belum ada data.</Text></Center>
      ) : (
        <ScrollArea>
          <Table striped highlightOnHover verticalSpacing="sm" miw={560}>
            <Table.Thead>
              <Table.Tr>
                {columns.map((c) => (
                  <Table.Th key={c.key} style={{ textAlign: c.align ?? "left" }}>{c.label}</Table.Th>
                ))}
                <Table.Th style={{ width: 90, textAlign: "right" }}>Aksi</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {rows.map((row: any) => (
                <Table.Tr key={row.id}>
                  {columns.map((c) => (
                    <Table.Td key={c.key} style={{ textAlign: c.align ?? "left" }}>
                      {c.render ? c.render(row) : (row[c.key] ?? "—")}
                    </Table.Td>
                  ))}
                  <Table.Td>
                    <Group gap={4} justify="flex-end">
                      {extraActions?.(row)}
                      <ActionIcon variant="subtle" onClick={() => openEdit(row)}><IconPencil size={16} /></ActionIcon>
                      <ActionIcon variant="subtle" color="red" onClick={() => setDeleteTarget(row)}><IconTrash size={16} /></ActionIcon>
                    </Group>
                  </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </ScrollArea>
      )}

      <Modal opened={opened} onClose={() => setOpened(false)} title={`${editing ? "Edit" : "Tambah"} ${title}`} centered size="lg">
        <form onSubmit={form.onSubmit((v) => save.mutate(v))}>
          <Grid>
            {fields.map((f) => (
              <Grid.Col key={f.name} span={{ base: 12, sm: f.span ?? 6 }}>
                {renderField(f)}
              </Grid.Col>
            ))}
          </Grid>
          <Button type="submit" mt="lg" loading={save.isPending}>Simpan</Button>
        </form>
      </Modal>

      <Modal opened={!!deleteTarget} onClose={() => setDeleteTarget(null)} title="Hapus data" centered size="sm">
        <Text size="sm" mb="lg">Yakin menghapus data ini? Tindakan tidak dapat dibatalkan.</Text>
        <Group justify="flex-end">
          <Button variant="default" onClick={() => setDeleteTarget(null)}>Batal</Button>
          <Button color="red" loading={del.isPending} onClick={() => del.mutate(deleteTarget.id)}>Hapus</Button>
        </Group>
      </Modal>
    </Card>
  );
}
