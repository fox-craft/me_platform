import DashboardRoundedIcon from "@mui/icons-material/DashboardRounded";
import AccountTreeRoundedIcon from "@mui/icons-material/AccountTreeRounded";
import AssignmentRoundedIcon from "@mui/icons-material/AssignmentRounded";
import SummarizeRoundedIcon from "@mui/icons-material/SummarizeRounded";
import TableChartRoundedIcon from "@mui/icons-material/TableChartRounded";
import StorageRoundedIcon from "@mui/icons-material/StorageRounded";
import HubRoundedIcon from "@mui/icons-material/HubRounded";
import AdminPanelSettingsRoundedIcon from "@mui/icons-material/AdminPanelSettingsRounded";
import MapRoundedIcon from "@mui/icons-material/MapRounded";
import CompareArrowsRoundedIcon from "@mui/icons-material/CompareArrowsRounded";
import ManageAccountsRoundedIcon from "@mui/icons-material/ManageAccountsRounded";
import DesignServicesRoundedIcon from "@mui/icons-material/DesignServicesRounded";
import MenuBookRoundedIcon from "@mui/icons-material/MenuBookRounded";
import type { ComponentType } from "react";
import type { SvgIconProps } from "@mui/material/SvgIcon";

export const ICONS: Record<string, ComponentType<SvgIconProps>> = {
  Dashboard: DashboardRoundedIcon,
  AccountTree: AccountTreeRoundedIcon,
  Assignment: AssignmentRoundedIcon,
  Summarize: SummarizeRoundedIcon,
  TableChart: TableChartRoundedIcon,
  Storage: StorageRoundedIcon,
  Hub: HubRoundedIcon,
  AdminPanelSettings: AdminPanelSettingsRoundedIcon,
  Map: MapRoundedIcon,
  Compare: CompareArrowsRoundedIcon,
  ManageAccounts: ManageAccountsRoundedIcon,
  DesignServices: DesignServicesRoundedIcon,
  MenuBook: MenuBookRoundedIcon,
};
