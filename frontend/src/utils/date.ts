import dayjs from "dayjs";
import utc from "dayjs/plugin/utc";

dayjs.extend(utc);

export function toLocalTime(
  time,
  format = "YYYY-MM-DD HH:mm:ss",
  nat_str = "--"
): string {
  if (time) return dayjs.utc(time).local().format(format);
  else return nat_str;
}
