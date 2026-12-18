import cv2
COLORS = {"motorcycle":(245,166,35),"helmet":(30,170,100),"no_helmet":(40,55,220)}
def draw_detections(frame, results):
    image = frame.copy()
    for item in results:
        x1,y1,x2,y2 = item["box"]
        color = COLORS.get(item["class_name"], (255,255,255))
        cv2.rectangle(image,(x1,y1),(x2,y2),color,2)
        label = f'{item["class_name"]} {item["confidence"]:.2f}'
        cv2.putText(image,label,(x1,max(20,y1-8)),cv2.FONT_HERSHEY_SIMPLEX,.55,color,2)
    return image
