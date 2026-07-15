import { ActionIcon, Badge, Group, Tooltip } from "@mantine/core";
import { IconEye } from "@tabler/icons-react";
import { CrudTable, type Column, type FormField } from "../../components/CrudTable";
import { openPdf } from "../../lib/pdf";

const columns: Column[] = [
  { key: "name", label: "Nama" },
  { key: "is_default", label: "Default", render: (r) => (r.is_default ? <Badge color="teal" variant="light">Default</Badge> : "—") },
  {
    key: "accent_color", label: "Warna", render: (r) => (
      <Group gap={6}>
        <span style={{ width: 14, height: 14, borderRadius: 4, background: r.accent_color, display: "inline-block", border: "1px solid #ccc" }} />
        <span>{r.accent_color}</span>
      </Group>
    ),
  },
  { key: "paper_size", label: "Kertas" },
];

const fields: FormField[] = [
  { name: "name", label: "Nama Template", type: "text", required: true },
  { name: "title_text", label: "Judul Dokumen", type: "text" },
  { name: "accent_color", label: "Warna Aksen (hex)", type: "text", placeholder: "#4f46e5" },
  { name: "paper_size", label: "Ukuran Kertas", type: "select", options: [{ value: "A4", label: "A4" }, { value: "LETTER", label: "Letter" }] },
  { name: "is_default", label: "Jadikan default", type: "switch" },
  { name: "show_logo", label: "Tampilkan logo", type: "switch" },
  { name: "show_terbilang", label: "Tampilkan terbilang", type: "switch" },
  { name: "show_signature", label: "Tampilkan tanda tangan", type: "switch" },
  { name: "signature_label", label: "Label tanda tangan", type: "text" },
  { name: "signature_name", label: "Nama penanda tangan", type: "text" },
  { name: "header_note", label: "Catatan header", type: "text", span: 12 },
  { name: "footer_note", label: "Catatan footer", type: "text", span: 12 },
  { name: "bank_info", label: "Info rekening pembayaran", type: "textarea", span: 12 },
  { name: "terms", label: "Syarat & ketentuan", type: "textarea", span: 12 },
];

export default function InvoiceTemplateTab() {
  return (
    <CrudTable
      title="Template Faktur"
      endpoint="/invoicing/invoice-templates/"
      columns={columns}
      fields={fields}
      defaultValues={{
        name: "Template Faktur", title_text: "FAKTUR PENJUALAN", accent_color: "#4f46e5", paper_size: "A4",
        is_default: true, show_logo: true, show_terbilang: true, show_signature: true,
        signature_label: "Hormat kami,", signature_name: "", header_note: "",
        footer_note: "Terima kasih atas kepercayaan Anda.", bank_info: "", terms: "",
      }}
      searchPlaceholder="Cari template…"
      extraActions={(row) => (
        <Tooltip label="Pratinjau PDF">
          <ActionIcon variant="subtle" color="gray" onClick={() => openPdf(`/invoicing/invoice-templates/${row.id}/preview/`)}>
            <IconEye size={16} />
          </ActionIcon>
        </Tooltip>
      )}
    />
  );
}
