## 1
The payment vendor calls it `createCharge`, wants amounts as strings and raises its own exceptions. If twenty files use it directly, a vendor change or upgrade touches all twenty.

## 2
`VendorGateway(PaymentGateway)` converts paise to the vendor's format, calls `createCharge` and turns their errors into `PaymentDeclined` or `GatewayUnavailable`. Only this class imports their library.

## 3
`Retrying(Logging(VendorGateway()))` gives both behaviours. Each wrapper calls the next through the same method. Order changes meaning: here each retry is logged separately.

## 4
A proxy has the same interface as the real object but controls access: it may return a cached answer, create the object on first use or refuse an unauthorised caller. Invalidation is the hard part.

## 5
`folder.size()` returns the sum of `child.size()` for each child, whether file or folder. New node types join without changing callers. Guard against cycles if links are allowed.

## 6
`video.publish(path)` can upload, transcode, make a thumbnail and notify. Callers need not know the order. Keep the facade thin, or it becomes a class that does everything.
