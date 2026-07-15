import dayjs from "dayjs";
import { CrudTable, type Column, type FormField } from "../../components/CrudTable";
import { useVehicleOptions } from "../../lib/useVehicles";
import { formatIDR, formatNum } from "../../lib/format";

const columns: Column[] = [
  { key: "vehicle_plate", label: "Kendaraan" },
  { key: "date", label: "Tanggal", render: (r) => dayjs(r.date).format("DD/MM/YYYY") },
  { key: "liters", label: "Liter", align: "right", render: (r) => formatNum(r.liters) },
  { key: "cost", label: "Biaya", align: "right", render: (r) => formatIDR(r.cost) },
  { key: "odometer", label: "Odometer (km)", align: "right", render: (r) => (r.odometer ? formatNum(r.odometer) : "—") },
];

export default function FuelTab() {
  const vehicles = useVehicleOptions();
  const fields: FormField[] = [
    { name: "vehicle", label: "Kendaraan", type: "select", required: true, options: vehicles },
    { name: "date", label: "Tanggal", type: "date", required: true },
    { name: "liters", label: "Liter", type: "number" },
    { name: "cost", label: "Biaya", type: "number", thousand: true },
    { name: "odometer", label: "Odometer (km)", type: "number", thousand: true },
  ];
  return (
    <CrudTable
      title="BBM"
      endpoint="/fleet/fuel-logs/"
      columns={columns}
      fields={fields}
      defaultValues={{ vehicle: "", date: dayjs().format("YYYY-MM-DD"), liters: 0, cost: 0, odometer: "" }}
      searchPlaceholder="Cari kendaraan…"
    />
  );
}
