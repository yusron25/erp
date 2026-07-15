import { Badge } from "@mantine/core";
import dayjs from "dayjs";
import { CrudTable, type Column, type FormField } from "../../components/CrudTable";
import { useVehicleOptions } from "../../lib/useVehicles";

const DOC_TYPE: Record<string, string> = { STNK: "STNK", KIR: "KIR", INSURANCE: "Asuransi", TAX: "Pajak" };

function expiryBadge(expiry: string | null) {
  if (!expiry) return <span>—</span>;
  const days = dayjs(expiry).startOf("day").diff(dayjs().startOf("day"), "day");
  const color = days < 0 ? "red" : days <= 30 ? "orange" : days <= 60 ? "yellow" : "teal";
  const label = days < 0 ? `Kedaluwarsa ${-days} hr` : `${days} hr lagi`;
  return (
    <Badge variant="light" color={color}>
      {dayjs(expiry).format("DD/MM/YYYY")} · {label}
    </Badge>
  );
}

const columns: Column[] = [
  { key: "vehicle_plate", label: "Kendaraan" },
  { key: "doc_type", label: "Dokumen", render: (r) => DOC_TYPE[r.doc_type] ?? r.doc_type },
  { key: "number", label: "Nomor" },
  { key: "expiry_date", label: "Masa Berlaku", render: (r) => expiryBadge(r.expiry_date) },
];

export default function DocumentsTab() {
  const vehicles = useVehicleOptions();
  const fields: FormField[] = [
    { name: "vehicle", label: "Kendaraan", type: "select", required: true, options: vehicles },
    { name: "doc_type", label: "Jenis Dokumen", type: "select", required: true, options: Object.entries(DOC_TYPE).map(([value, label]) => ({ value, label })) },
    { name: "number", label: "Nomor", type: "text" },
    { name: "issue_date", label: "Tanggal Terbit", type: "date" },
    { name: "expiry_date", label: "Masa Berlaku s/d", type: "date" },
  ];
  return (
    <CrudTable
      title="Dokumen"
      endpoint="/fleet/vehicle-documents/"
      columns={columns}
      fields={fields}
      defaultValues={{ vehicle: "", doc_type: "STNK", number: "", issue_date: "", expiry_date: "" }}
      searchPlaceholder="Cari nomor dokumen…"
    />
  );
}
