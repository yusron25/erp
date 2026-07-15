import { Tabs } from "@mantine/core";
import { IconUsersGroup, IconBuilding, IconBriefcase, IconCashBanknote } from "@tabler/icons-react";
import { PageHeader } from "../../components/PageHeader";
import EmployeesTab from "./EmployeesTab";
import DepartmentsTab from "./DepartmentsTab";
import PositionsTab from "./PositionsTab";
import ReimbursementsTab from "./ReimbursementsTab";

export default function EmployeePage() {
  return (
    <>
      <PageHeader title="Employee" subtitle="Karyawan, organisasi, dan reimbursement (→ jurnal otomatis)" />
      <Tabs defaultValue="karyawan" keepMounted={false}>
        <Tabs.List mb="lg">
          <Tabs.Tab value="karyawan" leftSection={<IconUsersGroup size={16} />}>Karyawan</Tabs.Tab>
          <Tabs.Tab value="departemen" leftSection={<IconBuilding size={16} />}>Departemen</Tabs.Tab>
          <Tabs.Tab value="jabatan" leftSection={<IconBriefcase size={16} />}>Jabatan</Tabs.Tab>
          <Tabs.Tab value="reimbursement" leftSection={<IconCashBanknote size={16} />}>Reimbursement</Tabs.Tab>
        </Tabs.List>
        <Tabs.Panel value="karyawan"><EmployeesTab /></Tabs.Panel>
        <Tabs.Panel value="departemen"><DepartmentsTab /></Tabs.Panel>
        <Tabs.Panel value="jabatan"><PositionsTab /></Tabs.Panel>
        <Tabs.Panel value="reimbursement"><ReimbursementsTab /></Tabs.Panel>
      </Tabs>
    </>
  );
}
