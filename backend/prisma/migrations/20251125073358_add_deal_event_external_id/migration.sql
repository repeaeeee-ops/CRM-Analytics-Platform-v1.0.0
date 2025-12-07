/*
  Warnings:

  - A unique constraint covering the columns `[dealId,externalId]` on the table `deal_events` will be added. If there are existing duplicate values, this will fail.
  - Added the required column `externalId` to the `deal_events` table without a default value. This is not possible if the table is not empty.

*/
-- AlterTable
ALTER TABLE "deal_events" ADD COLUMN     "externalId" INTEGER NOT NULL;

-- CreateIndex
CREATE UNIQUE INDEX "deal_events_dealId_externalId_key" ON "deal_events"("dealId", "externalId");
