"use client";

import { useDemo } from "@/components/providers/demo-provider";
import { cn } from "@/lib/utils";
import { PageHeader } from "@/components/ui/page-header";

export default function BulkEnrollmentPage() {
  const { role, workspace, notify } = useDemo();
  const canManage = role === "faculty" || role === "admin";

  return (
    <div className="min-h-screen bg-background p-4 md:p-8">
      <div className="max-w-3xl mx-auto">
        <div className="bg-white rounded-xl shadow p-6 md:p-8">
          <PageHeader
            eyebrow="Bulk enrollment"
            title="Bulk enrollment"
            description="Invite multiple students to your workspace at once."
          />
          {canManage && (
            <div className="bg-gray-50 rounded-lg p-4 mb-6">
              <h3 className="font-medium mb-2">Bulk Email Invites</h3>
              <p className="text-sm text-muted mb-3">
                Enter email addresses below, separated by commas or new lines.
              </p>
              <p className="text-xs text-muted">
                Only faculty and workspace administrators can perform bulk enrollment.
              </p>
            </div>
          )}
          {role === "student" && (
            <div className="bg-gray-50 rounded-lg p-4">
              <h3 className="font-medium mb-2">Invite Classmates</h3>
              <p className="text-sm text-muted">
                Share course invitations with your classmates to collaborate.
              </p>
            </div>
          )}
          {!canManage && role !== "student" && (
            <div className="bg-gray-50 rounded-lg p-4">
              <h3 className="font-medium mb-2">Workspace Settings</h3>
              <p className="text-sm text-muted">
                Bulk enrollment configuration is available to faculty and administrators.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}