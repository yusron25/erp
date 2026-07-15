import {
  Card,
  Stack,
  Group,
  ThemeIcon,
  Text,
  Badge,
  List,
  Alert,
  SimpleGrid,
} from "@mantine/core";
import { IconCircleCheck, IconInfoCircle, type Icon } from "@tabler/icons-react";
import { PageHeader } from "./PageHeader";

interface Props {
  title: string;
  subtitle: string;
  phase: string;
  icon: Icon;
  features: string[];
}

export function ModulePlaceholder({ title, subtitle, phase, icon: Icon, features }: Props) {
  return (
    <>
      <PageHeader
        title={title}
        subtitle={subtitle}
        action={
          <Badge size="lg" variant="light" color="indigo">
            {phase}
          </Badge>
        }
      />

      <Alert
        variant="light"
        color="indigo"
        icon={<IconInfoCircle size={18} />}
        mb="lg"
        radius="md"
      >
        Modul ini sudah memiliki kerangka API & navigasi. Logika bisnis akan
        dikembangkan sesuai roadmap pada fase terkait.
      </Alert>

      <SimpleGrid cols={{ base: 1, md: 2 }} spacing="lg">
        <Card withBorder radius="md" padding="lg">
          <Group mb="md">
            <ThemeIcon size={42} radius="md" variant="light">
              <Icon size={24} />
            </ThemeIcon>
            <Stack gap={0}>
              <Text fw={700}>Rencana Fitur</Text>
              <Text size="xs" c="dimmed">
                Cakupan modul {title}
              </Text>
            </Stack>
          </Group>
          <List
            spacing="xs"
            size="sm"
            icon={
              <ThemeIcon color="teal" size={20} radius="xl">
                <IconCircleCheck size={13} />
              </ThemeIcon>
            }
          >
            {features.map((f) => (
              <List.Item key={f}>{f}</List.Item>
            ))}
          </List>
        </Card>

        <Card withBorder radius="md" padding="lg" bg="var(--mantine-color-gray-0)">
          <Text fw={700} mb="xs">
            Endpoint API
          </Text>
          <Text size="sm" c="dimmed" mb="md">
            CRUD dasar sudah tersedia dan terdokumentasi otomatis.
          </Text>
          <Card withBorder radius="sm" padding="sm" bg="white">
            <Text size="sm" ff="monospace">
              GET /api/v1/{title.toLowerCase()}/
            </Text>
          </Card>
          <Text size="xs" c="dimmed" mt="sm">
            Lihat dokumentasi lengkap di <b>/api/docs/</b>
          </Text>
        </Card>
      </SimpleGrid>
    </>
  );
}
