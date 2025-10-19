// 这里存放本地图标，在 src/layout/index.vue 文件中加载，避免在首启动加载
import { addIcon } from "@iconify/vue/dist/offline";

// 本地菜单图标，后端在路由的 icon 中返回对应的图标字符串并且前端在此处使用 addIcon 添加即可渲染菜单图标
// @iconify-icons/ep
import Lollipop from "@iconify-icons/ep/lollipop";
import HomeFilled from "@iconify-icons/ep/home-filled";
addIcon("ep:lollipop", Lollipop);
addIcon("ep:home-filled", HomeFilled);
// @iconify-icons/ri
import Search from "@iconify-icons/ri/search-line";
import InformationLine from "@iconify-icons/ri/information-line";
addIcon("ri:search-line", Search);
addIcon("ri:information-line", InformationLine);

import UbuntuFill from "@iconify-icons/ri/ubuntu-fill";
import Menu from "@iconify-icons/ep/menu";
import Edit from "@iconify-icons/ep/edit";
import SetUp from "@iconify-icons/ep/set-up";
import TerminalWindowLine from "@iconify-icons/ri/terminal-window-line";
import Guide from "@iconify-icons/ep/guide";
import Card from "@iconify-icons/ri/bank-card-line";
import ListCheck from "@iconify-icons/ri/list-check";
import Histogram from "@iconify-icons/ep/histogram";
import Ppt from "@iconify-icons/ri/file-ppt-2-line";
import CheckboxCircleLine from "@iconify-icons/ri/checkbox-circle-line";
import FlUser from "@iconify-icons/ri/admin-line";
import Role from "@iconify-icons/ri/admin-fill";
import Dict from "@iconify-icons/ri/git-repository-line";
import Setting from "@iconify-icons/ri/settings-3-line";
import Dept from "@iconify-icons/ri/git-branch-line";
import Monitor from "@iconify-icons/ep/monitor";
import BaseApps from "@iconify/icons-ic/baseline-apps";
import baselineWorkspaces from "@iconify/icons-ic/baseline-workspaces";
import outlineEventNote from "@iconify/icons-ic/outline-event-note";
import terminalFill from "@iconify-icons/ri/terminal-fill";
import baselineFitbit from "@iconify/icons-ic/baseline-fitbit";
import baselineGroup from "@iconify/icons-ic/baseline-group";
import outlineLockPerson from "@iconify/icons-ic/outline-lock-person";
import outlineTrendingUp from "@iconify/icons-ic/outline-trending-up";
import baselineSecurity from "@iconify/icons-ic/baseline-security";
import baselineKey from "@iconify/icons-ic/baseline-key";
import outlineShoppingBasket from "@iconify/icons-ic/outline-shopping-basket";
import baselineBubbleChart from "@iconify/icons-ic/baseline-bubble-chart";

addIcon("ubuntuFill", UbuntuFill);
addIcon("menu", Menu);
addIcon("edit", Edit);
addIcon("setUp", SetUp);
addIcon("terminalWindowLine", TerminalWindowLine);
addIcon("guide", Guide);
addIcon("card", Card);
addIcon("listCheck", ListCheck);
addIcon("histogram", Histogram);
addIcon("ppt", Ppt);
addIcon("checkboxCircleLine", CheckboxCircleLine);
addIcon("flUser", FlUser);
addIcon("role", Role);
addIcon("dict", Dict);
addIcon("setting", Setting);
addIcon("dept", Dept);
addIcon("monitor", Monitor);
addIcon("baseapps", BaseApps);
addIcon("baselineWorkspaces", baselineWorkspaces);
addIcon("outlineEventNote", outlineEventNote);
addIcon("terminalFill", terminalFill);
addIcon("baselineFitbit", baselineFitbit);
addIcon("baselineGroup", baselineGroup);
addIcon("outlineLockPerson", outlineLockPerson);
addIcon("outlineTrendingUp", outlineTrendingUp);
addIcon("baselineSecurity", baselineSecurity);
addIcon("baselineKey", baselineKey);
addIcon("outlineShoppingBasket", outlineShoppingBasket);
addIcon("baselineBubbleChart", baselineBubbleChart);
