#!/usr/bin/env bash
# 数据库导出 / 导入脚本。通过 docker exec 调用容器内的 pg_dump / psql，宿主机无需安装 PostgreSQL 客户端。
#
# 用法:
#   ./db_backup.sh export [输出文件.sql]   导出全部结构+数据
#   ./db_backup.sh import <文件.sql>       清空数据库后导入该文件
#   ./db_backup.sh list                    列出已有备份
#
# 环境变量:
#   DB_CONTAINER(=user_order-db) DB_NAME(=user_order) DB_USER(=user_order_user)
#   BACKUP_DIR(=<脚本目录>/backups)
#   YES=1 跳过导入确认    FORCE=1 忽略其它活动连接

set -euo pipefail

DB_CONTAINER="${DB_CONTAINER:-user_order-db}"
DB_NAME="${DB_NAME:-user_order}"
DB_USER="${DB_USER:-user_order_user}"
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
BACKUP_DIR="${BACKUP_DIR:-$SCRIPT_DIR/backups}"

die() { printf '错误: %s\n' "$*" >&2; exit 1; }
ts()  { date +%Y%m%d_%H%M%S; }

need_container() {
  command -v docker >/dev/null || die "未找到 docker"
  [ "$(docker inspect -f '{{.State.Running}}' "$DB_CONTAINER" 2>/dev/null)" = "true" ] \
    || die "容器 $DB_CONTAINER 未在运行"
}

need_writable_dir() {
  mkdir -p "$BACKUP_DIR" 2>/dev/null || die "无法创建备份目录: $BACKUP_DIR"
  [ -w "$BACKUP_DIR" ] \
    || die "备份目录不可写: $BACKUP_DIR（sudo chown -R \"$USER\": \"$BACKUP_DIR\"，或设置 BACKUP_DIR）"
}

# 导出到 $1：先写 .partial，成功才改名，失败不会留下半截文件
dump_to() {
  local out="$1" tmp="$1.partial"
  if ! docker exec "$DB_CONTAINER" pg_dump -U "$DB_USER" -d "$DB_NAME" \
        --clean --if-exists --no-owner --no-privileges --encoding=UTF8 > "$tmp"; then
    rm -f "$tmp"
    die "pg_dump 失败"
  fi
  mv -f "$tmp" "$out"
}

cmd_export() {
  need_container; need_writable_dir
  local out="${1:-$BACKUP_DIR/${DB_NAME}_$(ts).sql}"
  dump_to "$out"
  printf '已导出: %s (%s)\n' "$out" "$(du -h "$out" | cut -f1)"
}

cmd_import() {
  local src="${1:-}"
  [ -n "$src" ] || die "缺少参数，用法: $0 import <文件.sql>"
  [ -f "$src" ] || die "文件不存在: $src"
  [ -r "$src" ] || die "文件不可读: $src"
  need_container; need_writable_dir

  head -c 4096 "$src" | grep -q 'PostgreSQL database dump' \
    || printf '警告: %s 不像是 pg_dump 生成的文件\n' "$src" >&2

  local others
  others="$(docker exec "$DB_CONTAINER" psql -U "$DB_USER" -d "$DB_NAME" -tAc \
    'select count(*) from pg_stat_activity
      where datname = current_database() and pid <> pg_backend_pid()')"
  if [ "$others" -gt 0 ] && [ "${FORCE:-0}" != 1 ]; then
    die "库上有 $others 个其它连接（后端可能在运行）。先停服务，或用 FORCE=1 强制继续"
  fi

  printf '\n目标库  : %s / %s\n导入文件: %s (%s)\n其它连接: %s\n' \
    "$DB_CONTAINER" "$DB_NAME" "$src" "$(du -h "$src" | cut -f1)" "$others"
  printf '操作    : 删除 public schema 下全部对象 -> 导入文件内容（单事务，失败自动回滚）\n'

  if [ "${YES:-0}" != 1 ]; then
    printf '此操作不可撤销。输入 yes 继续: '
    local ans=""
    read -r ans || ans=""
    [ "$ans" = "yes" ] || die "已取消"
  fi

  local pre="$BACKUP_DIR/pre_import_$(ts).sql"
  dump_to "$pre"
  printf '已兜底备份当前数据: %s\n' "$pre"

  {
    printf 'DROP SCHEMA public CASCADE;\nCREATE SCHEMA public;\n'
    cat "$src"
  } | docker exec -i "$DB_CONTAINER" psql -U "$DB_USER" -d "$DB_NAME" \
        -v ON_ERROR_STOP=1 --single-transaction -q \
    || die "导入失败，事务已回滚，原数据未变（兜底备份: $pre）"

  printf '\n导入完成，当前行数:\n'
  docker exec "$DB_CONTAINER" psql -U "$DB_USER" -d "$DB_NAME" -q -c 'ANALYZE'
  docker exec "$DB_CONTAINER" psql -U "$DB_USER" -d "$DB_NAME" \
    -c 'select relname as "表", n_live_tup as "行数" from pg_stat_user_tables order by 1'
}

cmd_list() {
  [ -d "$BACKUP_DIR" ] || { printf '备份目录不存在: %s\n' "$BACKUP_DIR"; return; }
  local f
  for f in "$BACKUP_DIR"/*.sql; do
    [ -e "$f" ] || { printf '暂无备份: %s\n' "$BACKUP_DIR"; return; }
  done
  ls -lht --time-style=long-iso "$BACKUP_DIR"/*.sql
}

usage() { sed -n '2,15p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; }

case "${1:-help}" in
  export) shift; cmd_export "$@" ;;
  import) shift; cmd_import "$@" ;;
  list)   cmd_list ;;
  help|-h|--help) usage ;;
  *) usage; die "未知命令: $1" ;;
esac