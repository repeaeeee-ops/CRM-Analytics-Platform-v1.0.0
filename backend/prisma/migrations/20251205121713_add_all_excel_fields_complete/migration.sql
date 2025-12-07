/*
  Warnings:

  - You are about to drop the column `CPL_snapshot` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `Call_success` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `checkbox` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `contacts_phone` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `createdAt` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `customer_category` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `event_old_status` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `event_responsible_id` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `is_duplicate` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `lead_answer` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `lead_check` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `lead_check_use` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `lead_comment` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `lead_each_lead_qualified_by_cc` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `lead_first_call_s` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `lead_first_mess` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `lead_initial_owner` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `lead_kvpa_other` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `lead_lead_exch` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `lead_market` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `lead_meeting_id` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `lead_meeting_scheduled` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `lead_pipeline` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `lead_preferred` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `lead_product` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `lead_purpose_of` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `lead_quality_color` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `lead_responsible` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `lead_source_de` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `lead_taken_into` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `lead_trand` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `lead_utm_uid` on the `amo_events` table. All the data in the column will be lost.
  - You are about to drop the column `payment_has` on the `amo_events` table. All the data in the column will be lost.
  - You are about to alter the column `Commission` on the `amo_events` table. The data in that column could be lost. The data in that column will be cast from `DoublePrecision` to `Decimal(65,30)`.
  - Made the column `date_created` on table `amo_events` required. This step will fail if there are existing NULL values in that column.

*/
-- AlterTable
ALTER TABLE "amo_events" DROP COLUMN "CPL_snapshot",
DROP COLUMN "Call_success",
DROP COLUMN "checkbox",
DROP COLUMN "contacts_phone",
DROP COLUMN "createdAt",
DROP COLUMN "customer_category",
DROP COLUMN "event_old_status",
DROP COLUMN "event_responsible_id",
DROP COLUMN "is_duplicate",
DROP COLUMN "lead_answer",
DROP COLUMN "lead_check",
DROP COLUMN "lead_check_use",
DROP COLUMN "lead_comment",
DROP COLUMN "lead_each_lead_qualified_by_cc",
DROP COLUMN "lead_first_call_s",
DROP COLUMN "lead_first_mess",
DROP COLUMN "lead_initial_owner",
DROP COLUMN "lead_kvpa_other",
DROP COLUMN "lead_lead_exch",
DROP COLUMN "lead_market",
DROP COLUMN "lead_meeting_id",
DROP COLUMN "lead_meeting_scheduled",
DROP COLUMN "lead_pipeline",
DROP COLUMN "lead_preferred",
DROP COLUMN "lead_product",
DROP COLUMN "lead_purpose_of",
DROP COLUMN "lead_quality_color",
DROP COLUMN "lead_responsible",
DROP COLUMN "lead_source_de",
DROP COLUMN "lead_taken_into",
DROP COLUMN "lead_trand",
DROP COLUMN "lead_utm_uid",
DROP COLUMN "payment_has",
ADD COLUMN     "call_success" TEXT,
ADD COLUMN     "contacts_phones" TEXT,
ADD COLUMN     "cpl_snapshot" DECIMAL(65,30),
ADD COLUMN     "event_created_by_id" INTEGER,
ADD COLUMN     "event_created_by_name" TEXT,
ADD COLUMN     "event_old_status_id" INTEGER,
ADD COLUMN     "lead_after_sales_service" BOOLEAN DEFAULT false,
ADD COLUMN     "lead_chat_resp_speed" INTEGER,
ADD COLUMN     "lead_check_user" TEXT,
ADD COLUMN     "lead_checkbox" TEXT,
ADD COLUMN     "lead_client_goal_met" BOOLEAN DEFAULT false,
ADD COLUMN     "lead_closed_reason_assigned" TEXT,
ADD COLUMN     "lead_comment_for_a_partner" TEXT,
ADD COLUMN     "lead_customer_category" TEXT,
ADD COLUMN     "lead_date_of_start" INTEGER,
ADD COLUMN     "lead_first_call_speed" INTEGER,
ADD COLUMN     "lead_first_message_speed" INTEGER,
ADD COLUMN     "lead_formname" TEXT,
ADD COLUMN     "lead_gclid" TEXT,
ADD COLUMN     "lead_gclientid" TEXT,
ADD COLUMN     "lead_is_duplicate" BOOLEAN DEFAULT false,
ADD COLUMN     "lead_kontur_meeting" TEXT,
ADD COLUMN     "lead_lead_exchange" TEXT,
ADD COLUMN     "lead_lead_exchange_iteration" TEXT,
ADD COLUMN     "lead_lead_source" TEXT,
ADD COLUMN     "lead_market_request" TEXT,
ADD COLUMN     "lead_meeting_is_scheduled" INTEGER DEFAULT 0,
ADD COLUMN     "lead_meeting_time" TEXT,
ADD COLUMN     "lead_meeting_w_developer_done" INTEGER DEFAULT 0,
ADD COLUMN     "lead_name" TEXT,
ADD COLUMN     "lead_number_of_bedrooms" TEXT,
ADD COLUMN     "lead_pipeline_id" INTEGER,
ADD COLUMN     "lead_pipeline_name" TEXT,
ADD COLUMN     "lead_preferred_areas" TEXT,
ADD COLUMN     "lead_price" DECIMAL(65,30),
ADD COLUMN     "lead_products" TEXT,
ADD COLUMN     "lead_purpose_of_purchase" TEXT,
ADD COLUMN     "lead_qualified_by_cc" TEXT,
ADD COLUMN     "lead_quality_control" TEXT,
ADD COLUMN     "lead_referer" TEXT,
ADD COLUMN     "lead_responsible_user_group" TEXT,
ADD COLUMN     "lead_responsible_user_id" INTEGER,
ADD COLUMN     "lead_responsible_user_name" TEXT,
ADD COLUMN     "lead_source_details" TEXT,
ADD COLUMN     "lead_status_active" BOOLEAN DEFAULT true,
ADD COLUMN     "lead_status_id" INTEGER,
ADD COLUMN     "lead_taken_into_work" BOOLEAN DEFAULT false,
ADD COLUMN     "lead_the_first_payment_has_been_made" INTEGER DEFAULT 0,
ADD COLUMN     "lead_tranid" TEXT,
ADD COLUMN     "lead_url_объявления" TEXT,
ADD COLUMN     "lead_ym_uid" TEXT,
ADD COLUMN     "lead_агент" TEXT,
ADD COLUMN     "lead_куда_отправить_каталог" TEXT,
ADD COLUMN     "lead_куда_отправить_презентацию" TEXT,
ADD COLUMN     "lead_лидоруб" TEXT,
ADD COLUMN     "lead_объявление" TEXT,
ADD COLUMN     "raw" JSONB,
ALTER COLUMN "date_created" SET NOT NULL,
ALTER COLUMN "date_created" SET DEFAULT CURRENT_TIMESTAMP,
ALTER COLUMN "Commission" SET DATA TYPE DECIMAL(65,30);

-- CreateIndex
CREATE INDEX "amo_events_lead_responsible_user_id_idx" ON "amo_events"("lead_responsible_user_id");

-- CreateIndex
CREATE INDEX "amo_events_lead_pipeline_id_idx" ON "amo_events"("lead_pipeline_id");

-- CreateIndex
CREATE INDEX "amo_events_lead_status_id_idx" ON "amo_events"("lead_status_id");

-- CreateIndex
CREATE INDEX "amo_events_date_created_idx" ON "amo_events"("date_created");
