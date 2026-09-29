import {
  Card,
  LinearProgress,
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
import { PROGRAMS } from "@/lib/mocks/fixtures";

export default function ProgramsPage() {
  return (
    <>
      <PageHeader title="Programs" description="All programs IITA is currently implementing or has completed." />
      <Card>
        <TableContainer>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Program</TableCell>
                <TableCell>Region</TableCell>
                <TableCell>Lead</TableCell>
                <TableCell>Projects</TableCell>
                <TableCell sx={{ width: 200 }}>Progress</TableCell>
                <TableCell>Status</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {PROGRAMS.map((program) => (
                <TableRow key={program.id} hover>
                  <TableCell>
                    <Link href={`/programs/${program.id}`} sx={{ textDecoration: "none", fontWeight: 600, "&:hover": { textDecoration: "underline" } }}>
                      {program.name}
                    </Link>
                  </TableCell>
                  <TableCell>{program.region}</TableCell>
                  <TableCell>{program.lead}</TableCell>
                  <TableCell className="tabular-nums">{program.projectsCount}</TableCell>
                  <TableCell>
                    <Stack spacing={0.5}>
                      <LinearProgress variant="determinate" value={program.progress} sx={{ height: 6, borderRadius: 4 }} />
                      <Typography variant="caption" color="text.secondary" className="tabular-nums">
                        {program.progress}%
                      </Typography>
                    </Stack>
                  </TableCell>
                  <TableCell>
                    <StatusChip status={program.status} />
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
