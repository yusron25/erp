import { useState } from "react";
import {
  Card,
  Select,
  Group,
  Button,
  Table,
  ScrollArea,
  Center,
  Loader,
  Text,
  Badge,
} from "@mantine/core";
import { DateInput } from "@mantine/dates";
import { notifications } from "@mantine/notifications";
import { useQuery } from "@tanstack/react-query";
import dayjs from "dayjs";
import { PageHeader } from "../../components/PageHeader";
import { api } from "../../lib/api";
import { formatNum, formatIDR } from "../../lib/format";

interface MetaOption {
  key: string;
  label: string;
}
interface MetaSource {
  key: string;
  label: string;
  group_by: MetaOption[];
  measures: MetaOption[];
}
interface Column {
  key: string;
  label: string;
}

const MONEY_KEYS = ["total", "debit", "credit"];

function formatCell(key: string, value: any) {
  if (MONEY_KEYS.includes(key)) return formatIDR(value);
  if (key === "quantity" || key === "count") return formatNum(value);
  return value;
}

export default function CustomReportPage() {
  const [source, setSource] = useState<string | null>(null);
  const [groupBy, setGroupBy] = useState<string | null>(null);
  const [from, setFrom] = useState<Date | null>(null);
  const [to, setTo] = useState<Date | null>(null);
  const [run, setRun] = useState(false);

  const { data: meta } = useQuery({
    queryKey: ["report", "custom", "meta"],
    queryFn: async () => (await api.get("/reports/custom/meta/")).data,
  });

  const sources: MetaSource[] = meta?.sources ?? [];
  const currentSource = sources.find((s) => s.key === source);

  const params = {
    source: source ?? undefined,
    group_by: groupBy ?? undefined,
    date_from: from ? dayjs(from).format("YYYY-MM-DD") : undefined,
    date_to: to ? dayjs(to).format("YYYY-MM-DD") : undefined,
  };

  const canRun = Boolean(source && groupBy);

  const { data, isFetching } = useQuery({
    queryKey: ["report", "custom", "run", params],
    queryFn: async () => (await api.get("/reports/custom/", { params })).data,
    enabled: run && canRun,
  });

  const columns: Column[] = data?.columns ?? [];
  const rows: any[] = data?.rows ?? [];
  const totals: Record<string, any> = data?.totals ?? {};

  const onSourceChange = (val: string | null) => {
    setSource(val);
    setGroupBy(null);
    setRun(false);
  };

  const exportCsv = async () => {
    try {
      const res = await api.get("/reports/custom/", {
        params: { ...params, export: "csv" },
        responseType: "blob",
      });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement("a");
      a.href = url;
      a.download = "custom_report.csv";
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch {
      notifications.show({ color: "red", message: "Gagal ekspor CSV" });
    }
  };

  return (
    <div>
      <PageHeader
        title="Laporan Kustom"
        subtitle="Bangun laporan sendiri: pilih sumber, kelompokkan, dan rentang tanggal"
      />

      <Card withBorder radius="md" mb="lg">
        <Group align="flex-end">
          <Select
            label="Sumber Data"
            placeholder="Pilih sumber"
            data={sources.map((s) => ({ value: s.key, label: s.label }))}
            value={source}
            onChange={onSourceChange}
          />
          <Select
            label="Kelompokkan"
            placeholder="Pilih pengelompokan"
            data={(currentSource?.group_by ?? []).map((g) => ({ value: g.key, label: g.label }))}
            value={groupBy}
            onChange={(v) => {
              setGroupBy(v);
              setRun(false);
            }}
            disabled={!currentSource}
          />
          <DateInput
            label="Dari"
            placeholder="Dari tanggal"
            valueFormat="DD/MM/YYYY"
            clearable
            value={from}
            onChange={setFrom}
          />
          <DateInput
            label="Sampai"
            placeholder="Sampai tanggal"
            valueFormat="DD/MM/YYYY"
            clearable
            value={to}
            onChange={setTo}
          />
          <Button onClick={() => setRun(true)} disabled={!canRun}>
            Jalankan Laporan
          </Button>
          <Button variant="light" onClick={exportCsv} disabled={!canRun}>
            Ekspor CSV
          </Button>
        </Group>
      </Card>

      {run && canRun && (
        <Card withBorder padding={0} radius="md">
          {isFetching ? (
            <Center p="xl">
              <Loader size="sm" />
            </Center>
          ) : rows.length === 0 ? (
            <Center p="xl">
              <Text c="dimmed" size="sm">
                Tidak ada data untuk parameter ini.
              </Text>
            </Center>
          ) : (
            <ScrollArea>
              <Table striped verticalSpacing="sm" miw={560}>
                <Table.Thead>
                  <Table.Tr>
                    {columns.map((c, i) => (
                      <Table.Th key={c.key} style={i === 0 ? undefined : { textAlign: "right" }}>
                        {c.label}
                      </Table.Th>
                    ))}
                  </Table.Tr>
                </Table.Thead>
                <Table.Tbody>
                  {rows.map((r, idx) => (
                    <Table.Tr key={idx}>
                      {columns.map((c, i) => (
                        <Table.Td key={c.key} style={i === 0 ? undefined : { textAlign: "right" }}>
                          {i === 0 ? (
                            <Text>{r[c.key] || <Badge variant="light" color="gray">—</Badge>}</Text>
                          ) : (
                            formatCell(c.key, r[c.key])
                          )}
                        </Table.Td>
                      ))}
                    </Table.Tr>
                  ))}
                </Table.Tbody>
                <Table.Tfoot>
                  <Table.Tr style={{ fontWeight: 700 }}>
                    {columns.map((c, i) => (
                      <Table.Td key={c.key} style={i === 0 ? undefined : { textAlign: "right" }}>
                        {i === 0 ? "Total" : formatCell(c.key, totals[c.key])}
                      </Table.Td>
                    ))}
                  </Table.Tr>
                </Table.Tfoot>
              </Table>
            </ScrollArea>
          )}
        </Card>
      )}
    </div>
  );
}
