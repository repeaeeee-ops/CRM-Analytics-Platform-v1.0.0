export interface AmoEventEntity {
    // A. Core event metadata
    dateCreated?: Date;
    eventId: string;
    eventCreatedAt?: number;
    eventType?: string;
    eventCreatedByName?: string;
    eventCreatedById?: number;
    event_responsible_id?: number; // Legacy field

    // B. Lead / deal context
    leadId?: number;
    leadUrl?: string;
    leadName?: string;
    leadCreatedAt?: number;
    leadUpdatedAt?: number;
    leadStatusActive?: boolean;
    leadResponsibleUserName?: string;
    leadResponsibleUserId?: number;
    leadResponsibleUserGroup?: string;
    leadPipelineName?: string;
    leadPipelineId?: number;
    leadStatusName?: string;
    leadStatusId?: number;
    eventOldStatusId?: number;

    // C. Lead custom fields
    leadRequestLocation?: string;
    leadCustomerCategory?: string;
    leadLeadSource?: string;
    leadSourceDetails?: string;
    leadLanguage?: string;
    leadMeeting?: string;
    leadDealType?: string;
    leadDeclineReason?: string;

    // D. Speed metrics
    leadFirstCallSpeed?: number | null;
    leadFirstMessageSpeed?: number | null;
    leadChatRespSpeed?: number | null;

    // E. Lead dates & IDs
    leadDateOfDeposit?: number;
    leadDateOfStart?: number;
    leadPartnerId?: string;

    // F. UTM & tracking
    leadUtmSource?: string;
    leadUtmMedium?: string;
    leadUtmCampaign?: string;
    leadUtmTerm?: string;
    leadUtmContent?: string;
    leadUtmReferrer?: string;
    leadYmUid?: string;
    leadCookies?: string;
    leadReferer?: string;
    leadReferrer?: string;
    leadGclientid?: string;
    leadGclid?: string;

    // G. Status flags
    leadNewLead?: boolean;
    leadTakenIntoWork?: boolean;
    leadNoAnswer?: boolean;
    leadClientResponded?: boolean;
    leadQualified?: number;
    leadMeetingIsScheduled?: number;
    leadMeetingTookPlace?: number;
    leadMeetingWDeveloperDone?: number;
    leadDeposit?: number;
    leadTheFirstPaymentHasBeenMade?: number;
    leadClientGoalMet?: boolean;
    leadAfterSalesService?: boolean;
    leadClosedReasonAssigned?: string | null;

    // H. Agents & CC
    leadInitialAgent?: string;
    leadLeadExchange?: string;
    leadLeadExchangeIteration?: string;
    leadQualifiedByCC?: string;
    leadCCResponsibleUser?: string;
    leadConfirmedZoomByCC?: string;

    // I. Quality & test
    leadIsTest?: boolean;
    leadIsDuplicate?: boolean;
    leadQualityControl?: string;

    // J. Contacts
    contactsId?: number;
    contactsPhones?: string;

    // K. Property info
    leadMarketRequest?: string;
    leadPropertyType?: string;
    leadPurposeOfPurchase?: string;
    leadNumberOfBedrooms?: string;
    leadPreferredAreas?: string;
    leadPrice?: number;

    // L. Additional info
    leadCheckUser?: string;
    leadЛидоруб?: string;
    leadАгент?: string;
    leadCommentForAPartner?: string;

    // M. Forms & tracking
    leadCheckbox?: string;
    leadTranid?: string;
    leadMeetingTime?: string;
    leadFormname?: string;
    leadFormid?: string;
    leadКудаОтправитьПрезентацию?: string;
    leadКудаОтправитьКаталог?: string;
    leadOrderid?: string;
    leadPaymentid?: string;
    leadProducts?: string;
    leadОбъявление?: string;
    leadUrlОбъявления?: string;
    leadKonturMeeting?: string;

    // N. Legacy fields (for compatibility)
    leadSource?: string; // For statistics
    commission?: number;
    cpl?: number;
    cplSnapshot?: number;
    callSuccess?: string;

    // O. System
    raw?: any;
}

export interface CreateAmoEventDto extends Partial<AmoEventEntity> {
    eventId: string;
}

export interface UpdateAmoEventDto extends Partial<CreateAmoEventDto> { }
