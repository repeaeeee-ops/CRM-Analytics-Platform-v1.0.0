/*
  Warnings:

  - You are about to drop the column `lead_meeting_by_developer` on the `amo_events` table. All the data in the column will be lost.
  - The `lead_qualified` column on the `amo_events` table would be dropped and recreated. This will lead to data loss if there is data in the column.
  - The `lead_meeting_scheduled` column on the `amo_events` table would be dropped and recreated. This will lead to data loss if there is data in the column.
  - The `lead_meeting_took_place` column on the `amo_events` table would be dropped and recreated. This will lead to data loss if there is data in the column.
  - The `lead_deposit` column on the `amo_events` table would be dropped and recreated. This will lead to data loss if there is data in the column.
  - You are about to alter the column `Commission` on the `amo_events` table. The data in that column could be lost. The data in that column will be cast from `Decimal(65,30)` to `DoublePrecision`.

*/
-- AlterTable
ALTER TABLE "amo_events" DROP COLUMN "lead_meeting_by_developer",
DROP COLUMN "lead_qualified",
ADD COLUMN     "lead_qualified" INTEGER DEFAULT 0,
DROP COLUMN "lead_meeting_scheduled",
ADD COLUMN     "lead_meeting_scheduled" INTEGER DEFAULT 0,
DROP COLUMN "lead_meeting_took_place",
ADD COLUMN     "lead_meeting_took_place" INTEGER DEFAULT 0,
DROP COLUMN "lead_deposit",
ADD COLUMN     "lead_deposit" INTEGER DEFAULT 0,
ALTER COLUMN "Commission" SET DATA TYPE DOUBLE PRECISION;
