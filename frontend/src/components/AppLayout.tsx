import { type ReactNode } from "react";
import {
  AppShell,
  Group,
  Burger,
  Text,
  ScrollArea,
  NavLink,
  Menu,
  Avatar,
  UnstyledButton,
  Badge,
  ThemeIcon,
  ActionIcon,
  Box,
  rem,
} from "@mantine/core";
import { useDisclosure } from "@mantine/hooks";
import {
  IconBuildingWarehouse,
  IconLogout,
  IconChevronDown,
  IconCalendarEvent,
  IconBell,
  IconUserCircle,
} from "@tabler/icons-react";
import { useLocation, useNavigate } from "react-router-dom";
import { navGroups } from "../nav";
import { useAuth } from "../lib/auth";

const ROLE_LABEL: Record<string, string> = {
  admin: "Administrator",
  accountant: "Akuntan",
  staff: "Staf",
  viewer: "Viewer",
};

export function AppLayout({ children }: { children: ReactNode }) {
  const [opened, { toggle }] = useDisclosure();
  const location = useLocation();
  const navigate = useNavigate();
  const { user, logout } = useAuth();

  const initials = (user?.first_name?.[0] ?? user?.username?.[0] ?? "U").toUpperCase();

  return (
    <AppShell
      header={{ height: 64 }}
      navbar={{ width: 268, breakpoint: "sm", collapsed: { mobile: !opened } }}
      padding="xl"
      styles={{
        main: { backgroundColor: "var(--app-canvas)" },
        header: { borderColor: "var(--mantine-color-gray-2)" },
        navbar: { borderColor: "var(--mantine-color-gray-2)" },
      }}
    >
      <AppShell.Header>
        <Group h="100%" px="lg" justify="space-between">
          <Group gap="sm">
            <Burger opened={opened} onClick={toggle} hiddenFrom="sm" size="sm" />
            <ThemeIcon size={38} radius="md" variant="filled" color="brand">
              <IconBuildingWarehouse size={22} stroke={1.8} />
            </ThemeIcon>
            <Box>
              <Text fw={800} fz="lg" lh={1} style={{ letterSpacing: "-0.02em" }}>
                ERP System
              </Text>
              <Text fz={10} fw={600} c="dimmed" tt="uppercase" style={{ letterSpacing: "0.14em" }}>
                Enterprise Suite
              </Text>
            </Box>
          </Group>

          <Group gap="md">
            <Badge
              variant="default"
              size="lg"
              radius="md"
              leftSection={<IconCalendarEvent size={13} />}
              visibleFrom="sm"
              styles={{ root: { fontWeight: 600, textTransform: "none" } }}
            >
              Periode {new Date().toISOString().slice(0, 7)}
            </Badge>
            <ActionIcon variant="subtle" color="gray" size="lg" radius="md" aria-label="Notifikasi">
              <IconBell size={19} stroke={1.7} />
            </ActionIcon>
            <Menu shadow="lg" width={230} position="bottom-end" radius="md">
              <Menu.Target>
                <UnstyledButton
                  px="xs"
                  py={6}
                  style={{ borderRadius: rem(10) }}
                  className="erp-usermenu"
                >
                  <Group gap="xs">
                    <Avatar color="brand" radius="xl" size={34} variant="filled">
                      {initials}
                    </Avatar>
                    <Box visibleFrom="sm" style={{ lineHeight: 1.15 }}>
                      <Text size="sm" fw={600}>
                        {user?.first_name || user?.username}
                      </Text>
                      <Text size="xs" c="dimmed">
                        {ROLE_LABEL[user?.role ?? ""] ?? user?.role}
                      </Text>
                    </Box>
                    <IconChevronDown size={14} color="var(--mantine-color-gray-5)" />
                  </Group>
                </UnstyledButton>
              </Menu.Target>
              <Menu.Dropdown>
                <Menu.Label>{user?.email || "Akun saya"}</Menu.Label>
                <Menu.Item leftSection={<IconUserCircle size={16} />} onClick={() => navigate("/settings")}>
                  Pengaturan & 2FA
                </Menu.Item>
                <Menu.Divider />
                <Menu.Item
                  color="red"
                  leftSection={<IconLogout size={16} />}
                  onClick={() => {
                    logout();
                    navigate("/login");
                  }}
                >
                  Keluar
                </Menu.Item>
              </Menu.Dropdown>
            </Menu>
          </Group>
        </Group>
      </AppShell.Header>

      <AppShell.Navbar p="md">
        <AppShell.Section grow component={ScrollArea} type="hover">
          {navGroups.map((group, gi) => {
            const items = group.items.filter(
              (item) => !item.roles || item.roles.includes(user?.role ?? ""),
            );
            if (items.length === 0) return null;
            return (
              <Box key={gi} mb="sm">
                {group.label && (
                  <Text
                    fz={11}
                    fw={700}
                    c="dimmed"
                    tt="uppercase"
                    px="sm"
                    mt="md"
                    mb={6}
                    style={{ letterSpacing: "0.06em" }}
                  >
                    {group.label}
                  </Text>
                )}
                {items.map((item) => {
                  const Icon = item.icon;
                  const active =
                    item.path === "/"
                      ? location.pathname === "/"
                      : location.pathname.startsWith(item.path);
                  return (
                    <NavLink
                      key={item.path}
                      className="erp-navlink"
                      label={item.label}
                      active={active}
                      variant="subtle"
                      leftSection={<Icon size={19} stroke={1.7} />}
                      onClick={() => {
                        navigate(item.path);
                        if (opened) toggle();
                      }}
                      mb={2}
                    />
                  );
                })}
              </Box>
            );
          })}
        </AppShell.Section>
        <AppShell.Section>
          <Box
            p="xs"
            style={{
              borderTop: "1px solid var(--mantine-color-gray-2)",
              textAlign: "center",
            }}
          >
            <Text fz={11} c="dimmed">
              ERP Enterprise · v0.1.0
            </Text>
          </Box>
        </AppShell.Section>
      </AppShell.Navbar>

      <AppShell.Main>{children}</AppShell.Main>
    </AppShell>
  );
}
