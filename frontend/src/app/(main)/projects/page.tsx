import NextLink from "next/link";
import {
  Card,
  Link,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Typography,
} from "@mui/material";
import { PageHeader } from "@/components/common/PageHeader";
import { StatusChip } from "@/components/common/StatusChip";
import { PROGRAMS, PROJECTS } from "@/lib/mocks/fixtures";

export default function ProjectsPage() {
  const programName = (id: string) => PROGRAMS.find((p) => p.id === id)?.name ?? "—";

  return (
    <>
      <PageHeader title="Projects" description="Every project reporting into an IITA program." />
      <Card>
        <TableContainer>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Project</TableCell>
                <TableCell>Program</TableCell>
                <TableCell>Country</TableCell>
                <TableCell>Timeline</TableCell>
                <TableCell>Status</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {PROJECTS.map((project) => (
                <TableRow key={project.id} hover>
                  <TableCell>
                    <Link href={`/projects/${project.id}`} sx={{ underline: "hover", fontWeight: 600 }}>
                      {project.name}
                    </Link>
                  </TableCell>
                  <TableCell>{programName(project.programId)}</TableCell>
                  <TableCell>{project.country}</TableCell>
                  <TableCell>
                    <Stack>
                      <Typography variant="caption" color="text.secondary">
                        {project.startDate} → {project.endDate}
                      </Typography>
                    </Stack>
                  </TableCell>
                  <TableCell>
                    <StatusChip status={project.status} />
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      </Card>
    </>
  );
}
